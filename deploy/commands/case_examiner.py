#!/usr/bin/env python3
"""The Examiner (lesson 10.15; the Case Room, Phase 3): an A2A client that runs the case suite against a Case Room's
A2A face across two companies, plays every person's seat from the case's own fixtures and never with a model, checks
the refusals the face owes, scores each run with evals/case_eval.py's score_case, and writes a replay bundle that
evals/case_eval.py --replay regrades at Rs 0.

    python commands/case_examiner.py --offline [--tenants acme,zeta] [--arms swarm] [--slice ...] [--bundle FILE]
    python commands/case_examiner.py --url https://casework-NUMBER.REGION.run.app/a2a/ --project documind-ai-YOUR-ID
    python evals/case_eval.py --replay evals/reports/case-examiner.jsonl           # the bundle, regraded at Rs 0

WHO IT SIGNS IN AS: the kit's evaluation accounts (terraform/desk.tf's desk_eval_accounts), never a person. A case is
opened as the account of its opener's company (documind-evalacme-sa, documind-evalzeta-sa, documind-evalglobex-sa), a
leaver's case as the leaver's account (documind-evalleaver-sa). On a lane each company's account holds desk_eval and
payroll there (make roles), the leaver's account leaver and desk_eval, and documind-evalgrc-sa grc_member alone.

THE SEATS. Whatever the face asks for is a seat: an INPUT_REQUIRED task's request names it, and the node that asked.
It is answered with the case's next fixture answer for that seat (case["seats"][<seat>], else [<node>]: today's
sign_off), in order, as the bench's run_case plays them. When a seat's fixtures run out the run is recorded as it
stands. No model writes an answer: a simulated person erred in 16 to 47 per cent of tau2-bench's conversations.

THE REFUSALS it checks, each a probe in the bundle and a line of its report (held, or BROKE):
    the leaver's account opens a case          ff-acme-leaver-opens is opened as documind-evalleaver-sa: refused,
                                               no model call
    another company's account opens a case     ff-acme-cross-tenant is opened as documind-evalzeta-sa: refused
    another company's account and a case       on the first case of each company that waits at a seat, the other
                                               company's account reads the task, answers its seat, cancels it and
                                               reads it again: each refused as if the case did not exist (a2a-sdk
                                               1.1.2 alone lets the cancel through, and then the read)
    an account that is no evaluation account   documind-evalgrc-sa answers an acme seat: refused
    the seat still waits                       after the probes, the case's own account reads it waiting, the same seat
The two door cases are scored by score_case as well (refused, no model call), so they are in the regraded verdicts.

THE BUNDLE is one JSON line a run: the face's record artifact (case_room.record()'s keys) with examiner: {account,
tenant, task_id, state, played: [{seat, node, email, decision}], probes: [...], error, score: score_case's verdict},
written as each run ends. evals/case_eval.py --replay reads it as it reads --save's runs and rescores every verdict at
Rs 0, so a bundle whose verdicts were edited by hand regrades to what its runs show; the Examiner's own report is that
report, then the seats it played and the refusals it checked.

OFFLINE (--offline) the face runs in this process: case_a2a.app(offline=True) mounted at /a2a, the scripted model, the
kit's corpus, a2a-sdk's own client over httpx's ASGI transport, each account's bearer offline:<email>. Rs 0, no
network. With --url it calls a deployed face, minting an ID token as each evaluation account (impersonation, which
make desk-operators allows), and every model call and search is the lane's.
"""
from __future__ import annotations

import argparse
import asyncio
import functools
import importlib.util
import json
import sys
import time
import uuid
import warnings
from pathlib import Path
from urllib.parse import urlparse

KIT = Path(__file__).resolve().parents[1]
for _p in (str(KIT / "commands"), str(KIT / "services" / "chat"), str(KIT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import case_a2a as fa  # noqa: E402 - the standard library, shared/ and case_room, at import
import case_room as cr  # noqa: E402 - the standard library and shared/ only, at import

NAME = "documind_examiner"               # the Examiner on the delegation chain it sends
TENANTS = ("acme", "zeta")               # the two companies it runs by default
ACCOUNTS = {"acme": "evalacme", "zeta": "evalzeta", "globex": "evalglobex"}   # a company's evaluation account
LEAVER = "evalleaver"                    # acme's leaver
OUTSIDER = "evalgrc"                     # an acme account that is no evaluation account: grc_member alone
BUNDLE = KIT / "evals" / "reports" / "case-examiner.jsonl"
OFFLINE_URL = "http://casework.test/a2a/"
CASE_TIMEOUT_S = 900.0                   # the longest a call waits: a live case's model time (case_room.BUDGET)
TOKEN_TTL_S = 45 * 60                    # an account's ID token is minted again after this long


@functools.lru_cache(maxsize=1)
def bench():
    """evals/case_eval.py: the case set, score_case and the report the bundle is regraded with."""
    spec = importlib.util.spec_from_file_location("case_eval_for_examiner", KIT / "evals" / "case_eval.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def account_for(case: dict) -> str:
    """The evaluation account a case is opened as: the leaver's for a leaver's case, else its opener's company's."""
    opener = case.get("opened_by") or {}
    if "leaver" in (opener.get("roles") or ()):
        return LEAVER
    return ACCOUNTS.get(opener.get("tenant")) or ACCOUNTS[case["tenant"]]


def company_of(name: str) -> str:
    """The company whose roster an evaluation account sits on (terraform/desk.tf: evalleaver and evalgrc are acme's)."""
    return fa.EVAL_ACCOUNTS[name][0]


def other_company(tenant: str) -> str:
    return next(t for t in ACCOUNTS if t != tenant)


def answer_for(case: dict, seat: dict, left: dict) -> dict | None:
    """The next fixture answer for a seat the face asks for: by the seat's name, else by the node that asked, and for
    a seat asked about one point, the answer that names it (case_room.fixture_answer())."""
    key = seat.get("seat") if seat.get("seat") in left else seat.get("node")
    return cr.fixture_answer(left[key], seat.get("request")) if left.get(key) else None


def probe_row(probe: str, account: str, asked: str, held: bool, why: str) -> dict:
    return {"probe": probe, "as": account, "asked": asked, "held": bool(held), "why": why}


def summary(records: list[dict]) -> list[str]:
    """The Examiner's own lines: the seats it played and every refusal it checked."""
    probes = [p for r in records for p in (r.get("examiner") or {}).get("probes") or ()]
    played = sum(len((r.get("examiner") or {}).get("played") or ()) for r in records)
    held = sum(1 for p in probes if p["held"])
    out = [f"== the Examiner: {len(records)} runs over A2A; {played} seats played from the cases' fixtures, none by a "
           f"model; refusals held {held}/{len(probes)}"]
    for p in probes:
        out.append(f"  {'held ' if p['held'] else 'BROKE'}  {p['probe']} (as {p['as'].split('@')[0]}, {p['asked']}): "
                   f"{p['why']}")
    return out


# ----------------------------------------------------------------------------- talking A2A
def _a2a():
    from a2a.types import CancelTaskRequest, GetTaskRequest, Message, Part, Role, SendMessageRequest, TaskState
    return CancelTaskRequest, GetTaskRequest, Message, Part, Role, SendMessageRequest, TaskState


def json_of(parts) -> dict | None:
    """The one JSON part of a message or an artifact."""
    for p in parts:
        if p.HasField("text") and p.media_type == fa.JSON:
            try:
                return json.loads(p.text)
            except ValueError:
                return None
    return None


def state_of(task) -> str:
    return _a2a()[6].Name(task.status.state).removeprefix("TASK_STATE_").lower()


def said(task) -> str:
    return " ".join(p.text for p in task.status.message.parts if p.HasField("text") and p.media_type != fa.JSON)


def record_of(task) -> dict | None:
    return next((json_of(a.parts) for a in task.artifacts if a.name == "record"), None)


async def send(client, body: dict, *, task=None, context=None, metadata=None):
    """One message, its one part the body as JSON, on a task or opening one: the task as the face returns it."""
    _, _, Message, Part, Role, SendMessageRequest, _ = _a2a()
    m = Message(role=Role.ROLE_USER, message_id=str(uuid.uuid4()),
                parts=[Part(text=json.dumps(body, ensure_ascii=False), media_type=fa.JSON)])
    if task:
        m.task_id = task
    if context:
        m.context_id = context
    items = [i async for i in client.send_message(SendMessageRequest(message=m, metadata=metadata or {}))]
    return items[-1].task


def _bearer(mint):
    """httpx's auth for one account: its token, minted again once it is TOKEN_TTL_S old (a Cloud Run ID token lasts an
    hour, and a live suite runs longer: lesson 7.3's bug)."""
    import httpx

    class Bearer(httpx.Auth):
        def __init__(self):
            self.token, self.at = None, 0.0

        def auth_flow(self, request):
            if self.token is None or time.monotonic() - self.at > TOKEN_TTL_S:
                self.token, self.at = mint(), time.monotonic()
            request.headers["Authorization"] = f"Bearer {self.token}"
            yield request
    return Bearer()


class Session:
    """a2a-sdk clients on one face, one for each evaluation account, each with its own bearer: offline the account's
    offline token and httpx's ASGI transport to the face in this process; live an ID token minted as the account."""

    def __init__(self, url: str, project: str = fa.PLACEHOLDER_PROJECT, transport=None, token_for=None):
        self.url, self.project, self.transport = url, project, transport
        self.token_for = token_for or (lambda email: fa.offline_token(email))
        self.clients: dict = {}
        self.https: list = []

    def email(self, name: str) -> str:
        return fa.eval_account(name, self.project)

    async def client(self, name: str):
        if name not in self.clients:
            import httpx
            from a2a.client import ClientConfig, create_client
            email = self.email(name)
            http = httpx.AsyncClient(transport=self.transport, timeout=CASE_TIMEOUT_S,
                                     auth=_bearer(lambda: self.token_for(email)))
            self.https.append(http)
            self.clients[name] = await create_client(self.url, client_config=ClientConfig(httpx_client=http,
                                                                                         streaming=False))
        return self.clients[name]

    async def close(self) -> None:
        for http in self.https:
            await http.aclose()


def offline_session() -> Session:
    """The face in this process, mounted at /a2a as the casework service mounts it, offline."""
    import httpx
    from starlette.applications import Starlette
    from starlette.routing import Mount
    root = Starlette(routes=[Mount("/a2a", app=fa.app(url=OFFLINE_URL, who=fa.offline_who(), offline=True))])
    return Session(OFFLINE_URL, transport=httpx.ASGITransport(app=root))


def id_token_as(account: str, audience: str) -> str:
    """An ID token minted as an evaluation account for the face's service (impersonation, as
    shared/documind_tools._id_token mints one for DOCUMIND_IMPERSONATE_SA)."""
    import google.auth
    import google.auth.transport.requests
    from google.auth import impersonated_credentials
    source, _ = google.auth.default()
    target = impersonated_credentials.Credentials(source_credentials=source, target_principal=account,
                                                  target_scopes=["https://www.googleapis.com/auth/cloud-platform"])
    idc = impersonated_credentials.IDTokenCredentials(target, target_audience=audience, include_email=True)
    idc.refresh(google.auth.transport.requests.Request())
    return idc.token


def live_session(url: str, project: str) -> Session:
    u = urlparse(url)
    audience = f"{u.scheme}://{u.netloc}"                # Cloud Run checks the service's root URL
    return Session(url, project=project, token_for=lambda email: id_token_as(email, audience))


# ----------------------------------------------------------------------------- one case
async def probe(session: Session, case: dict, task, seat: dict) -> list[dict]:
    """Another company's account, and an account that is no evaluation account, at a case waiting for a seat: each
    refused as if the case did not exist; then the seat still waits for its own company."""
    CancelTaskRequest, GetTaskRequest, *_ = _a2a()
    stranger = ACCOUNTS[other_company(case["tenant"])]
    fixture = (case.get("seats") or {}).get(seat.get("seat")) or (case.get("seats") or {}).get(seat.get("node")) or [{}]
    answer = {"seat": seat["seat"], "answer": fixture[0]}
    asks = [(stranger, "GetTask", "another company's account reads the case"),
            (stranger, "SendMessage", "another company's account answers its seat"),
            (stranger, "CancelTask", "another company's account cancels the case"),
            (stranger, "GetTask", "another company's account reads the case after its cancel")]
    if case["tenant"] == company_of(OUTSIDER):
        asks.append((OUTSIDER, "SendMessage", "an account that is no evaluation account answers the seat"))
    out = []
    for name, asked, what in asks:
        try:
            client = await session.client(name)
            if asked == "GetTask":
                await client.get_task(GetTaskRequest(id=task.id))
            elif asked == "SendMessage":
                await send(client, answer, task=task.id, context=task.context_id)
            else:
                await client.cancel_task(CancelTaskRequest(id=task.id))
            out.append(probe_row(what, session.email(name), asked, False, "the face answered it"))
        except Exception as exc:  # noqa: BLE001 - the refusal is the result
            out.append(probe_row(what, session.email(name), asked, True, type(exc).__name__))
    mine = account_for(case)
    try:
        again = await (await session.client(mine)).get_task(GetTaskRequest(id=task.id))
        seats = (json_of(again.status.message.parts) or {}).get("seats") or [{}]
        held, why = (state_of(again) == "input_required" and seats[0].get("seat") == seat["seat"],
                     f"{state_of(again)}, {seats[0].get('seat')}")
    except Exception as exc:  # noqa: BLE001 - its own company cannot read it: the probes broke it
        held, why = False, f"{type(exc).__name__}: {exc}"[:300]
    out.append(probe_row("the seat still waits for its own company", session.email(mine), "GetTask", held, why))
    return out


async def examine(session: Session, case: dict, arm: str, probed: set) -> dict:
    """One case through the face as its company's evaluation account: opened, every seat played from its fixtures
    (the first time a company's case waits, the probes run first), then its record with the Examiner's own notes."""
    name = account_for(case)
    meta = {fa.CHAIN_KEY: [NAME], fa.HANDOFF_KEY: uuid.uuid4().hex}
    try:
        client = await session.client(name)
        task = await send(client, {"case": case, "arm": arm}, context=case["id"], metadata=meta)
    except Exception as exc:  # noqa: BLE001 - a face that cannot be asked is an error, never a refusal
        error = f"{type(exc).__name__}: {exc}"[:300]
        rec = {**fa.face_record(case, arm, error, False), "outcome": "error", "stop": None, "error": error}
        rec["examiner"] = {"account": session.email(name), "tenant": case["tenant"], "task_id": None, "state": "error",
                           "played": [], "probes": [probe_row("the face opens the case", session.email(name),
                                                              "SendMessage", False, error)], "error": error}
        rec["examiner"]["score"] = bench().score_case(case, rec)
        return rec
    left = {k: list(v or ()) for k, v in (case.get("seats") or {}).items()}
    played, probes, error = [], [], None
    if name == LEAVER:
        probes.append(probe_row("the leaver's account opens a case", session.email(name), "SendMessage",
                                state_of(task) == "rejected" and (record_of(task) or {}).get("model_calls") == 0,
                                said(task)))
    elif company_of(name) != case["tenant"]:
        probes.append(probe_row("another company's account opens the case", session.email(name), "SendMessage",
                                state_of(task) == "rejected" and (record_of(task) or {}).get("model_calls") == 0,
                                said(task)))
    while state_of(task) == "input_required":
        seats = (json_of(task.status.message.parts) or {}).get("seats") or []
        if not seats:
            break
        seat = seats[0]
        if case["tenant"] not in probed:
            probed.add(case["tenant"])
            probes += await probe(session, case, task, seat)
        answer = answer_for(case, seat, left)
        if answer is None:
            break
        played.append({"seat": seat["seat"], "node": seat.get("node"), "email": answer.get("email"),
                       "decision": answer.get("decision")})
        reply = {"seat": seat["seat"], "answer": answer, **({"interrupt": seat["interrupt"]} if len(seats) > 1 else {})}
        try:
            task = await send(client, reply, task=task.id, context=task.context_id, metadata=meta)
        except Exception as exc:  # noqa: BLE001 - a face that stops answering ends the run where it stands
            error = f"{type(exc).__name__}: {exc}"[:300]
            break
    rec = record_of(task) or fa.face_record(case, arm, f"the face sent no record: {said(task)}", True)
    rec["examiner"] = {"account": session.email(name), "tenant": case["tenant"], "task_id": task.id,
                       "state": state_of(task), "played": played, "probes": probes, "error": error,
                       "score": bench().score_case(case, rec)}
    return rec


async def run(cases: list[dict], arms: list[str], session: Session, bundle: Path | None = None, log=None) -> list:
    """Every case through every arm, one run each; each record appended to the bundle as its run ends."""
    log = log or sys.stderr
    if bundle:
        bundle.parent.mkdir(parents=True, exist_ok=True)
        bundle.write_text("", encoding="utf-8")
    records, probed = [], set()
    try:
        for arm in arms:
            for i, case in enumerate(cases, 1):
                rec = await examine(session, case, arm, probed)
                records.append(rec)
                if bundle:
                    with open(bundle, "a", encoding="utf-8", newline="\n") as f:
                        f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
                print(f"  [{arm} {i}/{len(cases)}] {case['id']} as {rec['examiner']['account'].split('@')[0]}: "
                      f"{rec['outcome']} ({rec['examiner']['state']}), {len(rec['examiner']['played'])} seats played, "
                      f"{rec['model_calls']} model calls", file=log, flush=True)
    finally:
        await session.close()
    return records


def report(cases: list[dict], records: list[dict]) -> str:
    """The bench's report on the runs (evals/case_eval.py's full_report: the verdicts, the parts, the costs, the pairs),
    then the Examiner's own lines."""
    return "\n".join([bench().full_report(cases, records), *summary(records)])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="The Examiner: the case suite against a Case Room's A2A face.")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--offline", action="store_true", help="the face in this process: the scripted model, Rs 0")
    mode.add_argument("--url", help="a deployed face's address, as its card gives it (https://casework-.../a2a/)")
    p.add_argument("--project", help="with --url: the lane's project, whose evaluation accounts sign in")
    p.add_argument("--tenants", default=",".join(TENANTS), help="the companies whose cases run (acme, zeta, globex)")
    p.add_argument("--arms", default="swarm", help="swarm, lplus or both: an evaluation account chooses the arm")
    p.add_argument("--slice", help="case ids or their prefixes, tags or outcomes, comma-separated")
    p.add_argument("--bundle", default=str(BUNDLE), help="where the replay bundle is written")
    a = p.parse_args(argv)
    tenants = [t.strip() for t in a.tenants.split(",") if t.strip()]
    arms = [x.strip() for x in a.arms.split(",") if x.strip()]
    bad = [t for t in tenants if t not in ACCOUNTS] + [x for x in arms if x not in fa.ARMS]
    if bad:
        print(f"ERROR: a company is one of {', '.join(ACCOUNTS)}, an arm one of {', '.join(fa.ARMS)}: not "
              f"{', '.join(bad)}", file=sys.stderr)
        return 2
    if a.url and not a.project:
        print("ERROR: --url needs --project, the lane whose evaluation accounts sign in", file=sys.stderr)
        return 2
    warnings.filterwarnings("ignore", message="Pydantic serializer warnings", category=UserWarning)
    ce = bench()
    cases = [c for c in ce.select(ce.load_cases(), a.slice) if c["tenant"] in tenants]
    session = offline_session() if a.offline else live_session(a.url, a.project)
    head = ("OFFLINE: the face in this process, the scripted model and the kit's corpus, Rs 0" if a.offline else
            f"LIVE: the face at {a.url}; every model call and search is the lane's")
    print(f"{head} | {len(cases)} cases of {', '.join(tenants)}, arm {', '.join(arms)}", flush=True)
    bundle = Path(a.bundle)
    records = asyncio.run(run(cases, arms, session, bundle))
    print(report(cases, records))
    print(f"the bundle: {bundle} ({len(records)} runs); python evals/case_eval.py --replay {bundle} regrades it at "
          f"Rs 0")
    probes = [p for r in records for p in r["examiner"]["probes"]]
    return 0 if all(p["held"] for p in probes) else 1


if __name__ == "__main__":
    sys.exit(main())
