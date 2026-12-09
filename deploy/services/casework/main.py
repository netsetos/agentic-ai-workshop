"""documind-casework: the Case Room's casework worker on Cloud Run (the Case Room report's Phase 3). One route does the
work, and only Pub/Sub may call it; the Case Room's A2A face is served beside it:

    POST /work    Pub/Sub's push of one case message, {tenant, case_id, action}. Cloud Run's IAM admits one invoker,
                  documind-caseworkpush-sa (terraform/casework.tf); the code then verifies the Google ID token for
                  SELF_URL (shared/iap.bearer_email) and admits that account alone, before the body is read, and the
                  envelope must come from the documind-casework-push subscription. Anything else is a 401 and a
                  casework_verify_failed or casework_refused row. Then worker.handle(): the switch, the case file, the
                  lease, the board, the hand-over.
    /a2a/         the Case Room's A2A face (commands/case_a2a.py), mounted once the board's saver is open
                  (mount_face()): its card at /a2a/.well-known/agent-card.json, JSON-RPC at /a2a/. A case opened over
                  A2A keeps its board on the worker's own Cloud SQL saver. The caller is the account its token proves
                  (case_a2a.lane_who: an ID token minted for SELF_URL, or an IAP assertion), and the face's own rules
                  hold it to its company and roles. Cloud Run's IAM admits the push account alone today, so another
                  caller needs roles/run.invoker on this service first: the Examiner's evaluation accounts are callers
                  of documind-chat alone in sa.tf's caller graph (tools/check_authz.py), and binding them here is the
                  author's decision, not this file's
    GET /health

The board is kept in the chat service's Cloud SQL database (CHECKPOINT_DSN, the same Secret Manager secret, mounted the
same way), opened once for the life of the process in the lifespan (lesson 8.5's rule) and never set up here:
migrate.py's job made the tables. A DSN that is not Postgres refuses to start: a board in memory or in a file would
die with the instance, and its cases with it. Every role calls Gemini on location global, as the Desk agent does, and
every search is the lane's rag-api with an ID token minted as documind-casework-sa (shared/documind_tools.retrieve),
which rag-api admits once that account may invoke documind-api and sits on the case tenant's roster.

One delivery at a time (Cloud Run's concurrency 1, terraform/casework.tf; one gunicorn worker): a delivery holds its
case's lease and runs the graph for up to worker.WORK_BUDGET_S, on a thread of its own, off the event loop.

THE TRACES go to Cloud Trace (tracing(), as rag-api sends its own): a case_room.delivery span a delivery, with the
Case Room's case_room.<step> spans under it, each with its arm, step and role and the model calls and rupees it spent,
and the delivery's action: never a passage, a note, a question, a fact or a figure. documind-casework-sa writes them
(roles/cloudtrace.agent, terraform/casework.tf). A tracer that cannot start is a missing span, never a missing worker.
"""
from __future__ import annotations

import json
import logging
import os
import sys
from contextlib import ExitStack, asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response

import worker  # its import puts commands/ and services/chat/ on the path, as the image lays them out
import case_board  # noqa: E402 - commands/case_board.py, which the Dockerfile copies in
from shared import iap  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)  # bare JSON -> Cloud Run jsonPayload
log = logging.getLogger("documind.casework")

SELF_URL = os.environ.get("SELF_URL", "").rstrip("/")
CHECKPOINT_DSN = os.environ.get("CHECKPOINT_DSN", "")


def expected_caller() -> str | None:
    """The one account that may call /work: Pub/Sub's push identity, never the worker's own."""
    return f"{worker.PUSH_ACCOUNT}@{worker.PROJECT}.iam.gserviceaccount.com".lower() if worker.PROJECT else None


def _refuse(reason: str) -> JSONResponse:
    log.warning(json.dumps({"event": "casework_verify_failed", "reason": reason}))
    return JSONResponse({"detail": "this endpoint answers its own Pub/Sub push only"}, status_code=401)


def verify(headers) -> JSONResponse | None:
    """None when the request carries a Google ID token for SELF_URL from the push account; else the 401."""
    want = expected_caller()
    if not want:
        return _refuse("not_configured")
    try:
        email = iap.bearer_email(headers, SELF_URL)
    except iap.IapError:
        return _refuse("invalid_token" if (headers.get("authorization") or "") else "no_token")
    if email != want:
        return _refuse("wrong_caller")
    return None


def mount_face(app: FastAPI, saver):
    """The Case Room's A2A face (commands/case_a2a.py) at /a2a, on the board's own saver, its card naming
    SELF_URL + "/a2a/". A mounted app's lifespan never runs, so lifespan() drains the face's handler at shutdown."""
    import case_a2a  # commands/case_a2a.py, which the Dockerfile copies in; a2a-sdk's http-server extra serves it
    face = case_a2a.app(url=SELF_URL + "/a2a/", who=case_a2a.lane_who(SELF_URL), checkpointer=saver)
    app.mount("/a2a", face)
    return face


def tracing(project: str):
    """The process's tracer: a batch of spans at a time to Cloud Trace, under the service's name, as rag-api's
    (services/rag-api/main.py). Returns the provider, which lifespan() shuts down (the last batch sent), or None when
    it cannot start (a log row says so)."""
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.cloud_trace import CloudTraceSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        provider = TracerProvider(resource=Resource.create({"service.name": "documind-casework"}))
        provider.add_span_processor(BatchSpanProcessor(CloudTraceSpanExporter(project_id=project or None)))
        trace.set_tracer_provider(provider)
        return provider
    except Exception as e:  # noqa: BLE001 - a missing span, never a missing worker
        log.warning(json.dumps({"event": "casework_trace_off", "error": type(e).__name__}))
        return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """The tracer, the board's saver, the Firestore client, the live board and the A2A face, once for the process."""
    if not CHECKPOINT_DSN.startswith(case_board.POSTGRES):
        raise RuntimeError("CHECKPOINT_DSN must be the Cloud SQL Postgres DSN (terraform/cloudsql.tf's secret, which "
                           "terraform/casework.tf mounts): a board in memory or in a file dies with the instance")
    from google.cloud import firestore
    provider = tracing(worker.PROJECT)
    with ExitStack() as stack:
        if provider is not None:
            stack.callback(provider.shutdown)            # the last batch of spans, sent as the process ends
        db = firestore.Client(project=worker.PROJECT or None)
        saver = case_board.checkpointer(CHECKPOINT_DSN, stack)
        board = case_board.Board(saver, worker.ARM, live=True)
        app.state.deps = worker.Deps(db, board, worker.Settings(db))
        face = mount_face(app, saver)
        try:
            yield
        finally:
            await face.state.handler.aclose()


app = FastAPI(title="documind-casework", lifespan=lifespan)


@app.post("/work")
async def work(request: Request) -> Response:
    try:
        refused = await run_in_threadpool(verify, request.headers)     # the token, before the body is read
        if refused:
            return refused
        raw = await request.body()
        status, _ = await run_in_threadpool(worker.handle, raw, request.app.state.deps)
        return Response(status_code=status)
    except Exception as e:  # noqa: BLE001 - Pub/Sub delivers a 5xx again; the trace would carry nothing useful
        log.warning(json.dumps({"event": "casework_error", "where": "work", "error": type(e).__name__}))
        return Response(status_code=503)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "arm": worker.ARM, "work_budget_s": worker.WORK_BUDGET_S}
