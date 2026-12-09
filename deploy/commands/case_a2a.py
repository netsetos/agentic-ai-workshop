#!/usr/bin/env python3
"""The Case Room's A2A face (the Case Room, Phase 3): a case served over A2A with a2a-sdk 1.1.2, the version the chat
image pins, for DocuMind's own interface, the Examiner (commands/case_examiner.py, lesson 10.15) and any partner
agent. The design is the Case Room report's "The Case Room also speaks A2A outward"; this file builds the face, and
the casework service mounts it on the board's own saver (services/casework/main.py's mount_face()):

    app.mount("/a2a", case_a2a.app(url=SELF_URL + "/a2a/", who=case_a2a.lane_who(SELF_URL), checkpointer=saver))
    python commands/case_a2a.py --card --url https://casework-NUMBER.asia-south1.run.app/a2a/     # the agent card
    python commands/case_a2a.py --serve [--port 8090]      # offline on 127.0.0.1: the scripted model, the kit's corpus

THE MAPPING. A case is an A2A task, and the case id is its context id. Each person's seat is the task's INPUT_REQUIRED
state. The statement, and the memo and the letter once the draft holds them, are artifacts; the hand-over completes
the task.

    open a case     a message whose one part is JSON (media type application/json): {"case": {...}, "arm": "swarm"},
                    the case in evals/ff_cases.jsonl's row shape. Its id becomes the task's context id. The graph is
                    case_room.build(arm), on one thread a task, case:<tenant>:<case>:<arm>:<task>, so a case run
                    twice never shares a board
    a seat          an interrupt in the graph. The task's status message is the seat's typed request: the interrupt's
                    payload as the graph wrote it, the node that asked, the interrupt's id and its response schema, in
                    a JSON part, and one sentence for a person. No seat's name is read from a list here: whatever
                    interrupts is a seat, named by its payload's "seat" (else by its node)
    an answer       a message on the same task, {"seat": <name>, "answer": {...}} (and "interrupt": <id> when two
                    seats wait at once), resumed as Command(resume=answer) on the case's own thread. The graph's own
                    rules then hold the person the answer names (case_room.refuse_decision: four eyes, a payroll
                    person of the case's company). An answer the face refuses never reaches the graph, and the seat
                    stays open, its request sent again with the reason
    artifacts       statement, memo and letter (text); handover and record (JSON). The record is case_room.record():
                    the board, the registrar's events, every model call and the totals, which the Examiner scores
    the end         the hand-over completes the task. Every other end of the graph rejects it, its status message
                    giving the Case Room's own outcome and stop (the door, the gate's pause, a fact the case lacks, no
                    document covering a line, the resignation withdrawn, a rejection, a stop). An error fails it;
                    CancelTask, from the case's own company, cancels it, and no seat can be answered after

WHO MAY DO WHAT. The caller is the account its request proves (lane_who(): an IAP assertion, or an ID token minted
for the casework service, as shared/iap.identity reads them), its company the roster's (shared/tenancy.tenant_for) and
its roles its roles there (shared/roles.roles_for): never a request field. Each rule is code in this file, and runs
before the graph does:

    open a case     the case is the caller's own company's, and the caller's own roles open a case (people_ops or
                    payroll: ff_case.opener_ok, the rule the Case Room's door holds the opener to). The leaver's
                    account, which holds the leaver's role, is refused; so is an account of another company
    name an opener  an evaluation account plays the opener its fixture names; any other account opens a case in its
                    own name, whatever the message says
    choose an arm   an evaluation account only, swarm or lplus: as only desk_eval callers choose the Desk's arm
    read a case     tasks are kept per company (the task store's owner is the caller's company), so to an account of
                    another company a case does not exist, as GET /v1/cases/{id} answers another tenant 404. Within
                    the company, an account whose roles open cases reads them, and so does an evaluation account
    answer a seat   only an evaluation account in an evaluation tenant: roles.py's desk_eval, the role that lets a
                    caller choose the Desk's arm (services/chat/desk.py), held in one of the kit's own tenants (acme,
                    zeta, globex: commands/lane.py's GOLDEN_TENANTS). It plays the person its fixture names. People
                    answer seats in DocuMind's own interface, behind IAP; everyone else is refused here
    cancel a case   the case's own company. a2a-sdk 1.1.2 cancels a live task for any caller who knows its id, and
                    saves the cancelled task under that caller's owner, where the caller can then read the statement;
                    the face's request handler looks the task up as the caller first (1.1.4's owner-scoped cancel)

The face's own refusals and each request's end are one log line, {"event": "case_a2a", ...}: the account, its company,
the case and the task, never a fact, a note or an answer's words.

OFFLINE (app(offline=True), offline_who()). The scripted model (case_room.scripted()) and the kit's corpus in rag-api's
place (case_room.offline_corpus()), one graph run at a time; the caller is the account its bearer token names,
"offline:<email>", on a roster of the kit's evaluation accounts (OFFLINE_ROSTER). Never on a lane.

WHAT THE FACE DOES NOT DO YET (Phase 3's rest): the task store and each run's treasurer live in the process, so a face
that restarts reads a case's board back from the checkpointer and starts its spend again; no streaming and no push
notifications; the A2A version is 1.0 alone. Serving needs a2a-sdk's http-server extra (sse-starlette), which the
chat image's pins leave out: the casework image pins a2a-sdk[http-server]==1.1.2, as the peer's image does.
"""
from __future__ import annotations

import argparse
import asyncio
import functools
import json
import logging
import re
import sys
import threading
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
for _p in (str(KIT / "commands"), str(KIT / "services" / "chat"), str(KIT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import case_room as cr  # noqa: E402 - the standard library and shared/ only, at import
from shared import ff_case  # noqa: E402

log = logging.getLogger("documind.case.a2a")

NAME = "documind_case_room"              # the card's name, and the Case Room's name on a delegation chain
CARD_VERSION = "2026-10-26"
JSON, TEXT = "application/json", "text/plain"
EVAL_ROLE = "desk_eval"                  # shared/roles.py: the eval accounts' role (services/chat/desk.py's EVAL_ROLE)
EVAL_TENANTS = ("acme", "zeta", "globex")   # the kit's own tenants: commands/lane.py's GOLDEN_TENANTS
ARMS = ("swarm", "lplus")                # the arms with a graph: A* asks no seat and hands nothing over
CHAIN_KEY, HANDOFF_KEY = "documind_chain", "documind_handoff_id"   # services/chat/peer.py's, services/agent/chain.py's
CASE_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,79}$")
ARTIFACT_TEXTS = ("statement", "memo", "letter")   # the draft's texts a person reads, once the draft holds them
POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="documind-case-a2a")   # the graph's runs, off the loop
PLACEHOLDER_PROJECT = "documind-ai-YOUR-ID"


def eval_account(name: str, project: str = PLACEHOLDER_PROJECT) -> str:
    """One of the kit's evaluation accounts (terraform/desk.tf's desk_eval_accounts), by its short name."""
    return f"documind-{name}-sa@{project}.iam.gserviceaccount.com"


# The kit's five evaluation accounts (terraform/desk.tf), each on one company's roster, with the roles the Examiner
# needs of them: on a lane, make roles gives evalacme, evalzeta and evalglobex payroll beside desk_eval, the leaver's
# account keeps the leaver's role and desk_eval (smoke/smoke_desk.py), and evalgrc keeps grc_member alone.
EVAL_ACCOUNTS: dict[str, tuple[str, tuple[str, ...]]] = {
    "evalacme": ("acme", ("employee", "desk_eval", "payroll")),
    "evalzeta": ("zeta", ("employee", "desk_eval", "payroll")),
    "evalglobex": ("globex", ("employee", "desk_eval", "payroll")),
    "evalleaver": ("acme", ("leaver", "desk_eval")),
    "evalgrc": ("acme", ("grc_member",)),
}
OFFLINE_ROSTER = {eval_account(name): entry for name, entry in EVAL_ACCOUNTS.items()}


# ----------------------------------------------------------------------------- who may do what
def evaluator(who: dict) -> bool:
    """An evaluation account in an evaluation tenant: desk_eval held in one of the kit's own tenants."""
    return EVAL_ROLE in (who.get("roles") or ()) and who.get("tenant") in EVAL_TENANTS


def may_read(who: dict) -> bool:
    """The account reads its company's cases: its roles open cases (ff_case.OPENERS), or it is an evaluation account."""
    return bool(who.get("tenant")) and (bool(set(who.get("roles") or ()) & set(ff_case.OPENERS)) or evaluator(who))


def owner_of(who: dict) -> str:
    """The task store's owner for this caller: its company when it may read cases, else a name that owns nothing."""
    return f"tenant:{who['tenant']}" if may_read(who) else f"none:{who.get('email') or '-'}"


def refuse_open(who: dict, body: dict | None, context_id: str | None = None) -> str | None:
    """Why the face will not open this case for this caller, or None. The Case Room's own door runs after it, inside
    the graph, on the opener the case names."""
    if not who.get("email"):
        return "the request proves no account"
    if not who.get("tenant"):
        return f"{who['email']} is on no company's roster"
    case = (body or {}).get("case")
    if not isinstance(case, dict) or not CASE_ID.match(str(case.get("id") or "")):
        return 'a case is opened with one JSON object, {"case": {...}}, whose case has an id'
    if context_id and context_id != case["id"]:
        return f"a case's context id is its case id, {case['id']}"
    if case.get("tenant") != who["tenant"]:
        return "the case is not your company's: an account opens its own company's cases only"
    barred = ff_case.opener_ok({"email": who["email"], "roles": list(who.get("roles") or ()), "tenant": who["tenant"]},
                               who["tenant"])
    if barred:
        return barred
    arm = body.get("arm")
    if arm is not None and not evaluator(who):
        return "arm is for evaluation accounts (desk_eval)"
    if (arm or "swarm") not in ARMS:
        return f"an arm here is {' or '.join(ARMS)}: A* asks no seat and hands nothing over"
    if case.get("opened_by") is not None and not isinstance(case["opened_by"], dict):
        return "opened_by is one object: {email, roles, tenant}"
    return None


def opener_of(who: dict, case: dict) -> dict:
    """Whom the case names as its opener: the fixture's, played by an evaluation account; else the caller itself."""
    if evaluator(who) and isinstance(case.get("opened_by"), dict):
        return dict(case["opened_by"])
    return {"email": who["email"], "roles": list(who.get("roles") or ()), "tenant": who["tenant"]}


def schema_misses(answer: dict, schema) -> list[str]:
    """What an answer lacks against a seat's JSON Schema: each required key, and each value outside its enum. A schema
    the face cannot read asks nothing of it here: the node holds the answer to its own rules."""
    if not isinstance(schema, dict):
        return []
    out = [f"{k} is required" for k in schema.get("required") or () if answer.get(k) in (None, "")]
    for k, spec in (schema.get("properties") or {}).items():
        enum = spec.get("enum") if isinstance(spec, dict) else None
        if k in answer and isinstance(enum, list) and answer[k] not in enum:
            out.append(f"{k} is one of {', '.join(str(v) for v in enum)}")
    return out


def refuse_seat(who: dict, case: dict, body: dict | None, pending: list[dict]) -> str | None:
    """Why the face will not hand this answer to the graph, or None: only an evaluation account of the case's own
    company answers a seat over A2A, and only a seat the case waits for, with an answer that fits its schema."""
    if not evaluator(who):
        return ("a seat is answered in DocuMind's own interface; over A2A only an evaluation account (desk_eval) of an "
                "evaluation tenant plays one")
    if who.get("tenant") != (case or {}).get("tenant"):
        return "the case is not your company's"
    if not pending:
        return "the case waits for no seat"
    body = body or {}
    seat, named = body.get("seat"), body.get("interrupt")
    hits = [p for p in pending if p["seat"] == seat and named in (None, p["interrupt"])]
    if not hits:
        return f"the case waits for {', '.join(repr(p['seat']) for p in pending)}, not {seat!r}"
    if len(hits) > 1:
        return "more than one seat of that name waits: name the one you answer by its interrupt id"
    if not isinstance(body.get("answer"), dict):
        return 'an answer is one JSON object: {"seat": ..., "answer": {...}}'
    misses = schema_misses(body["answer"], hits[0].get("response_schema"))
    if misses:
        return "the answer does not fit the seat's schema: " + "; ".join(misses)
    return None


def chain_of(metadata: dict | None) -> list[str]:
    """The delegation chain a request came along (services/agent/chain.py's chain_of): the Archivist's hop extends
    it, so a partner's agent that hands a case here is on the chain the peer reads."""
    chain = (metadata or {}).get(CHAIN_KEY) or []
    return [str(a) for a in (chain if isinstance(chain, list) else [chain])]


# ----------------------------------------------------------------------------- what a message carries
def _whole(value):
    """A data part's numbers as the case wrote them: google.protobuf.Value keeps every number as a double, so a whole
    number is read back as an int (a case holds no fractional figure: shared/ff_case.FACTS)."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {k: _whole(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_whole(v) for v in value]
    return value


def body_from(texts: list[tuple[str, str]], datas: list) -> tuple[dict | None, str | None]:
    """A message's one JSON object, from its parts: a text part of media type application/json (or any text part that
    is one JSON object), else a data part. (body, None), or (None, why)."""
    for media, text in texts:
        try:
            body = json.loads(text)
        except ValueError:
            if media == JSON:
                return None, "its application/json part is not JSON"
            continue
        if isinstance(body, dict):
            return body, None
    for data in datas:
        if isinstance(data, dict):
            return _whole(data), None
    return None, ('a message here is one JSON object: {"case": {...}} opens a case, {"seat": ..., "answer": {...}} '
                  'answers a seat')


def pending_of(snapshot) -> list[dict]:
    """The seats a case waits for, from the graph's state snapshot: each pending interrupt with its seat (the payload's
    "seat", else the node that asked), the node, the interrupt's id, the payload and its response schema."""
    nodes = {i.id: t.name for t in getattr(snapshot, "tasks", ()) or () for i in getattr(t, "interrupts", ()) or ()}
    out = []
    for i in getattr(snapshot, "interrupts", ()) or ():
        value = i.value
        seat = value.get("seat") if isinstance(value, dict) and value.get("seat") else nodes.get(i.id)
        out.append({"seat": seat, "node": nodes.get(i.id), "interrupt": i.id, "request": value,
                    "response_schema": getattr(i, "response_schema", None)})
    return out


def seat_message(case_id: str, pending: list[dict], refused: str | None = None) -> tuple[str, dict]:
    """An INPUT_REQUIRED task's status message: a sentence for a person, and the typed request as data."""
    who = ", ".join(f"the {str(p['seat']).replace('_', ' ')}" for p in pending)
    text = (f"Case {case_id} waits for {who}. Answer on this task with one JSON object: "
            f'{{"seat": "{pending[0]["seat"]}", "answer": {{...}}}}'
            + (', with "interrupt": <its id>, as more than one seat waits' if len(pending) > 1 else "") + ".")
    if refused:
        text = f"Your last answer was refused: {refused}. " + text
    return text, {"case": case_id, "seats": pending, "refused": refused}


def end_of(rec: dict) -> tuple[str, str, dict]:
    """How a task ends for a record: completed with the hand-over, rejected for every other end of the graph."""
    state = "completed" if rec.get("outcome") == "handed_over" else "rejected"
    text = f"Case {rec.get('case')} ended {rec.get('outcome')}: {rec.get('stop') or '-'}."
    return state, text, {"case": rec.get("case"), "outcome": rec.get("outcome"), "stop": rec.get("stop"),
                         "handover": (rec.get("handover") or {}).get("key")}


def face_record(case: dict, arm: str | None, why: str, offline: bool) -> dict:
    """The record of a case the face refused to open, in case_room.record()'s keys: no board, no model call, the
    refusal as the registrar's one event. evals/case_eval.py scores it as it scores the door's refusal."""
    return {"case": (case or {}).get("id"), "arm": arm if arm in ARMS else "swarm", "offline": offline,
            "outcome": "refused", "stop": f"the A2A face: {why}", "statement": "", "raw_draft": None,
            "draft_checks": None, "tracks": None, "sheet": "", "passages": [], "evidence": [], "calculations": [],
            "clocks": [], "statuses": {}, "points": [], "findings": [], "decisions": [], "handover": None,
            "shadow": None, "interpretations": [], "advocacy": [], "awaiting": [], "inventory": [], "memo": None,
            "letter": None,
            "pages": [], "review": None,
            "plan_by": None, "dispatched": {}, "events": [cr.event("a2a_face", "facts", "the case", why)],
            "refused_writes": 1, "human_touches": 0, "calls": [], "model_calls": 0, "inr": 0.0, "rag_inr": 0.0,
            "budget": None, "error": None}


def thread_of(tenant: str, case_id: str, arm: str, task_id: str) -> str:
    """The case's checkpoint thread: run_case's case:<tenant>:<case>:<arm>, and the task, one board a task."""
    return f"case:{tenant}:{case_id}:{arm}:{task_id}"


def _log(action: str, who: dict, case_id, task_id, outcome: str, why: str | None, started: float) -> None:
    log.info(json.dumps({"event": "case_a2a", "action": action, "case": case_id, "task_id": task_id,
                         "tenant": who.get("tenant"), "account": who.get("email"), "outcome": outcome, "reason": why,
                         "seconds": round(time.monotonic() - started, 2)}))


# ----------------------------------------------------------------------------- the runs
@dataclass
class Run:
    """One task's case: what the graph is invoked with, kept between the task's requests."""
    task: str
    case: dict
    arm: str
    tenant: str
    ctx: dict                         # the graph's context: llm, treasurer, calls, and the chain it came along
    touches: int = 0                  # seat answers handed to the graph
    events: int = 0                   # the registrar's events on the board after the task's last request

    @property
    def config(self) -> dict:
        return {"configurable": {"thread_id": thread_of(self.tenant, self.case["id"], self.arm, self.task)},
                "recursion_limit": 200}


class Face:
    """The Case Room behind the face: a graph an arm on one checkpointer, the model a case calls (llm_for), and each
    live task's Run. Offline, graph runs take turns (the corpus is put in rag-api's place for the whole process)."""

    def __init__(self, offline: bool = False, checkpointer=None, llm_for=None):
        self.offline = offline
        self.checkpointer = checkpointer
        self.llm_for = llm_for or (cr.scripted if offline else self._gemini)
        self.graphs: dict = {}
        self.runs: dict[str, Run] = {}
        self.turns = threading.Lock() if offline else None
        self._guard = threading.Lock()
        self._live = None

    def _gemini(self, case: dict):
        if self._live is None:
            self._live = cr.gemini()
        return self._live

    def graph(self, arm: str):
        with self._guard:
            if arm not in self.graphs:
                if self.checkpointer is None:
                    from langgraph.checkpoint.memory import InMemorySaver
                    self.checkpointer = InMemorySaver()
                self.graphs[arm] = cr.build(arm, self.checkpointer)
            return self.graphs[arm]

    def open(self, task_id: str, who: dict, body: dict, chain: list[str]) -> Run:
        case = {**body["case"], "opened_by": opener_of(who, body["case"])}
        ctx = {"llm": self.llm_for(case), "treasurer": cr.Treasurer(), "calls": [], "chain": list(chain),
               "live": not self.offline}
        run = Run(task=task_id, case=case, arm=body.get("arm") or "swarm", tenant=who["tenant"], ctx=ctx)
        self.runs[task_id] = run
        return run

    def again(self, task_id: str, tenant: str, case_id: str, arm: str, touches: int) -> Run | None:
        """A task's Run read back from the checkpointer, when this process did not open it: its spend starts again."""
        snap = self.graph(arm).get_state({"configurable": {"thread_id": thread_of(tenant, case_id, arm, task_id)}})
        case = (snap.values or {}).get("case")
        if not case:
            return None
        run = Run(task=task_id, case=case, arm=arm, tenant=tenant, touches=touches,
                  ctx={"llm": self.llm_for(case), "treasurer": cr.Treasurer(), "calls": [], "chain": [],
                       "live": not self.offline},
                  events=len((snap.values or {}).get("events") or ()))
        self.runs[task_id] = run
        return run

    def forget(self, task_id: str) -> None:
        self.runs.pop(task_id, None)

    def invoke(self, run: Run, value):
        """The graph run, to its next seat or its end, then the state it left: (out, snapshot)."""
        graph = self.graph(run.arm)
        with (self.turns or nullcontext()), (cr.offline_corpus() if self.offline else nullcontext()):
            out = graph.invoke(value, run.config, context=run.ctx)
            return out, graph.get_state(run.config)

    def snapshot(self, run: Run):
        return self.graph(run.arm).get_state(run.config)

    def record(self, run: Run, values: dict, task_id: str, context_id: str) -> dict:
        rec = cr.record(run.case, run.arm, values, run.ctx["treasurer"], run.ctx["calls"], run.touches)
        thread = run.config["configurable"]["thread_id"]
        return {**rec, "offline": self.offline, "a2a": {"task_id": task_id, "context_id": context_id, "thread": thread}}


async def _off_loop(fn, *args):
    """A blocking call (a graph run, a checkpoint read) in POOL, so the face's event loop keeps serving."""
    return await asyncio.get_running_loop().run_in_executor(POOL, functools.partial(fn, *args))


# ----------------------------------------------------------------------------- the a2a-sdk classes
_BUILT: dict = {}


def _a2a() -> dict:
    """The a2a-sdk classes the face is made of, built on first use, so this module imports without a2a-sdk."""
    if _BUILT:
        return _BUILT
    from a2a.auth.user import User
    from a2a.server.agent_execution import AgentExecutor, SimpleRequestContextBuilder
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.routes import DefaultServerCallContextBuilder
    from a2a.server.tasks import TaskUpdater
    from a2a.types import Part, Role, Task, TaskState, TaskStatus
    from a2a.utils.errors import TaskNotFoundError

    class Caller(User):
        """The account a request proves, as the task store sees it: its user_name is the owner its tasks are kept
        under (owner_of())."""

        def __init__(self, owner: str, proven: bool):
            self._owner, self._proven = owner, proven

        @property
        def is_authenticated(self) -> bool:
            return self._proven

        @property
        def user_name(self) -> str:
            return self._owner

    class Callers(DefaultServerCallContextBuilder):
        """Each request's caller, from who(request), into the call context; its credentials are dropped from the
        headers the context keeps, once read."""

        def __init__(self, who):
            self._who = who

        def build(self, request):
            ctx = super().build(request)
            try:
                who = dict(self._who(request) or {})
            except Exception:  # noqa: BLE001 - a request nothing verifies is nobody, refused by every rule
                who = {}
            headers = ctx.state.get("headers") or {}
            for h in ("authorization", "x-goog-iap-jwt-assertion", "x-documind-assertion"):
                headers.pop(h, None)
            ctx.state["who"] = who
            ctx.user = Caller(owner_of(who), bool(who.get("email")))
            return ctx

    class CaseContexts(SimpleRequestContextBuilder):
        """A case's context id is its case id: an opening message that names none is given the case's."""

        async def build(self, context, params=None, task_id=None, context_id=None, task=None):
            if params is not None and not task_id and not params.message.task_id and not params.message.context_id:
                body, _ = body_of(params.message)
                case = (body or {}).get("case")
                if isinstance(case, dict) and CASE_ID.match(str(case.get("id") or "")):
                    params.message.context_id = case["id"]
            return await super().build(context=context, params=params, task_id=task_id, context_id=context_id,
                                       task=task)

    class CaseHandler(DefaultRequestHandler):
        """a2a-sdk's handler, with a task looked up as the caller before it is cancelled or followed: 1.1.2 finds a
        live task by its id alone there, for any caller."""

        async def on_cancel_task(self, params, context):
            if await self.task_store.get(params.id, context) is None:
                raise TaskNotFoundError
            return await super().on_cancel_task(params, context)

        async def on_subscribe_to_task(self, params, context):
            if await self.task_store.get(params.id, context) is None:
                raise TaskNotFoundError
            async for event in super().on_subscribe_to_task(params, context):
                yield event

    def message(up, text: str, data: dict | None = None):
        parts = [Part(text=text, media_type=TEXT)] + ([json_part(data)] if data is not None else [])
        return up.new_agent_message(parts)

    class CaseExecutor(AgentExecutor):
        """The Case Room's graph behind A2A: a new task opens a case, an answer on a waiting task resumes it."""

        def __init__(self, face: Face):
            self.face = face

        async def execute(self, context, event_queue) -> None:
            face, who, started = self.face, context.call_context.state.get("who") or {}, time.monotonic()
            up = TaskUpdater(event_queue, context.task_id, context.context_id)
            body, why = body_of(context.message)
            if context.current_task is None:
                # A new task's first event is the Task itself, submitted (a2a-sdk 1.1.2's active_task.py).
                await event_queue.enqueue_event(Task(id=context.task_id, context_id=context.context_id,
                                                     status=TaskStatus(state=TaskState.TASK_STATE_SUBMITTED),
                                                     history=[context.message] if context.message else []))
                why = why or refuse_open(who, body, context.context_id)
                case = (body or {}).get("case") if isinstance((body or {}).get("case"), dict) else {}
                if why:
                    rec = face_record(case, (body or {}).get("arm"), why, face.offline)
                    await self._end(up, rec)
                    _log("open", who, case.get("id"), context.task_id, "refused", why, started)
                    return
                run = face.open(context.task_id, who, body, chain_of(context.metadata))
                value, action = {"case": run.case, "arm": run.arm}, "open"
            else:
                run = face.runs.get(context.task_id) or await _off_loop(self._again, context, who)
                if run is None:
                    await up.failed(message(up, "The case's board could not be read back: it cannot be resumed."))
                    _log("seat", who, context.context_id, context.task_id, "failed", "no board", started)
                    return
                snap = await _off_loop(face.snapshot, run)
                pending = pending_of(snap)
                if not pending:                     # a task that waits on a board with no open seat: nothing resumes
                    await up.failed(message(up, "The case's board holds no open seat: it cannot be resumed."))
                    face.forget(run.task)
                    _log("seat", who, run.case.get("id"), context.task_id, "failed", "no open seat", started)
                    return
                why = why or refuse_seat(who, run.case, body, pending)
                if why:
                    await self._waiting(up, run, snap, pending, why, context)
                    _log("seat", who, run.case.get("id"), context.task_id, "refused", why, started)
                    return
                value, action = _resume(body, pending), "seat"
                run.touches += 1
            try:
                _, snap = await _off_loop(face.invoke, run, value)
            except Exception as exc:  # noqa: BLE001 - a failed run is the task's end, or a seat that stays open
                why = f"{type(exc).__name__}: {exc}"[:300]
                snap = await _off_loop(face.snapshot, run)
                pending = pending_of(snap)
                if action == "seat" and pending:
                    run.touches -= 1
                    await self._waiting(up, run, snap, pending, why, context)
                    _log(action, who, run.case.get("id"), context.task_id, "refused", why, started)
                    return
                values = {**(snap.values or {}), "status": "error", "stop": why}
                rec = {**face.record(run, values, context.task_id, context.context_id), "error": why}
                await self._artifacts(up, values, rec)
                await up.failed(message(up, f"Case {run.case.get('id')} failed: {why}.", {"error": why}))
                face.forget(run.task)
                _log(action, who, run.case.get("id"), context.task_id, "failed", why, started)
                return
            outcome = await self._publish(up, run, snap, context)
            _log(action, who, run.case.get("id"), context.task_id, outcome, None, started)

        def _again(self, context, who: dict):
            task = context.current_task
            first, _ = body_of(task.history[0]) if task.history else (None, None)
            arm = (first or {}).get("arm") or "swarm"
            if arm not in ARMS or not who.get("tenant"):
                return None
            answers = sum(1 for m in task.history[1:] if m.role == Role.ROLE_USER)
            return self.face.again(context.task_id, who["tenant"], task.context_id, arm, answers)

        async def _artifacts(self, up, values: dict, rec: dict) -> None:
            draft, handover = values.get("draft") or {}, values.get("handover") or values.get("shadow") or {}
            for name in ARTIFACT_TEXTS:
                text = draft.get(name) or handover.get(name)        # the memo and the letter go with the hand-over
                if isinstance(text, str) and text.strip():
                    await up.add_artifact([Part(text=text, media_type=TEXT)], artifact_id=name, name=name)
            if values.get("handover"):
                await up.add_artifact([json_part(values["handover"])], artifact_id="handover", name="handover")
            await up.add_artifact([json_part(rec)], artifact_id="record", name="record")

        async def _waiting(self, up, run: Run, snap, pending: list[dict], refused: str | None, context) -> None:
            seat = pending[0]["seat"] if pending else None
            values = cr.waiting(dict(snap.values or {}), seat)       # the legal seat after a hand-over keeps it
            await self._artifacts(up, values, self.face.record(run, values, context.task_id, context.context_id))
            text, data = seat_message(run.case.get("id"), pending, refused)
            await up.requires_input(message(up, text, data))

        async def _end(self, up, rec: dict) -> str:
            await up.add_artifact([json_part(rec)], artifact_id="record", name="record")
            state, text, data = end_of(rec)
            await (up.complete if state == "completed" else up.reject)(message(up, text, data))
            return rec["outcome"]

        async def _publish(self, up, run: Run, snap, context) -> str:
            values = dict(snap.values or {})
            events = values.get("events") or []
            new, run.events = events[run.events:], len(events)
            pending = pending_of(snap)
            if pending:
                # An answer the graph refused (a decision the registrar did not admit) sends the seat's request again.
                refused = next((e["why"] for e in reversed(new) if e.get("zone") == "decisions" and not e.get("ok")),
                               None)
                await self._waiting(up, run, snap, pending, refused, context)
                return f"awaiting_{pending[0]['seat']}"
            rec = self.face.record(run, values, context.task_id, context.context_id)
            await self._artifacts(up, values, rec)
            self.face.forget(run.task)
            state, text, data = end_of(rec)
            await (up.complete if state == "completed" else up.reject)(message(up, text, data))
            return rec["outcome"]

        async def cancel(self, context, event_queue) -> None:
            who, started = context.call_context.state.get("who") or {}, time.monotonic()
            up = TaskUpdater(event_queue, context.task_id, context.context_id)
            self.face.forget(context.task_id)
            await up.cancel(message(up, "The case was stopped over A2A: no seat can be answered and nothing is "
                                        "handed over."))
            _log("cancel", who, context.context_id, context.task_id, "canceled", None, started)

    _BUILT.update(Caller=Caller, Callers=Callers, CaseContexts=CaseContexts, CaseHandler=CaseHandler,
                  CaseExecutor=CaseExecutor)
    return _BUILT


def _resume(body: dict, pending: list[dict]):
    """The Command an answer resumes the graph with: the answer itself for the one seat that waits, else keyed by the
    interrupt it answers."""
    from langgraph.types import Command
    if len(pending) == 1:
        return Command(resume=body["answer"])
    hit = next(p for p in pending if p["seat"] == body.get("seat") and body.get("interrupt") in (None, p["interrupt"]))
    return Command(resume={hit["interrupt"]: body["answer"]})


def json_part(data):
    """One JSON text part: a data part would carry every number as a double (google.protobuf.Value)."""
    from a2a.types import Part
    return Part(text=json.dumps(data, ensure_ascii=False, default=str), media_type=JSON)


def body_of(message) -> tuple[dict | None, str | None]:
    """A protobuf Message's one JSON object (body_from())."""
    if message is None:
        return None, "no message"
    from google.protobuf.json_format import MessageToDict
    texts = [(p.media_type, p.text) for p in message.parts if p.HasField("text")]
    datas = [MessageToDict(p.data) for p in message.parts if p.HasField("data")]
    return body_from(texts, datas)


# ----------------------------------------------------------------------------- the card and the app
DESCRIPTION = ("DocuMind's Case Room: one employee's full and final settlement under India's Labour Codes, carried as "
               "a case by a team of agents on a typed board, from the facts a payroll person confirms to a hand-over "
               "to the payroll queue that a second payroll person signs. A case is a task; each person's seat is a "
               "pause for input; the statement and the hand-over are its artifacts.")
SKILL = ("Open a case with one JSON part, {\"case\": {...}} in evals/ff_cases.jsonl's row shape, its company yours. "
         "Answer a seat on the same task with {\"seat\": ..., \"answer\": {...}}: an evaluation account of an "
         "evaluation tenant only. The record artifact holds the board, every model call and the totals.")


def card(url: str):
    """The face's agent card: JSON-RPC at url (A2A 1.0), no streaming, no push, one skill. It names no company and no
    person."""
    from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
    return AgentCard(name=NAME, description=DESCRIPTION, version=CARD_VERSION,
                     supported_interfaces=[AgentInterface(url=url, protocol_binding="JSONRPC", protocol_version="1.0")],
                     capabilities=AgentCapabilities(streaming=False, push_notifications=False),
                     default_input_modes=[JSON], default_output_modes=[JSON, TEXT],
                     skills=[AgentSkill(id="full_and_final_case", name="A full and final case", description=SKILL,
                                        tags=["full-and-final", "payroll", "labour-codes", "india", "case"],
                                        input_modes=[JSON], output_modes=[JSON, TEXT])])


def card_json(url: str) -> dict:
    from a2a.server.request_handlers.response_helpers import agent_card_to_dict
    return agent_card_to_dict(card(url))


def app(*, url: str, who, offline: bool = False, checkpointer=None, llm_for=None):
    """The face as one Starlette app, its card at /.well-known/agent-card.json and JSON-RPC at /, which the casework
    service mounts at /a2a on the board's saver (services/casework/main.py's mount_face()).
    url is the address on the card, the mount's, with its trailing slash (a client posts to exactly that). who(request)
    is the caller: lane_who() on a lane, offline_who() offline. checkpointer is the board's saver (an InMemorySaver when
    none is given; the chat service's Postgres saver on a lane). A mounted app's lifespan never runs, so the service's
    own shutdown drains the face: await face_app.state.handler.aclose()."""
    k = _a2a()
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from a2a.server.tasks import InMemoryTaskStore
    from starlette.applications import Starlette
    face = Face(offline=offline, checkpointer=checkpointer, llm_for=llm_for)
    the_card = card(url)
    store = InMemoryTaskStore(owner_resolver=lambda ctx: ctx.user.user_name)
    handler = k["CaseHandler"](agent_executor=k["CaseExecutor"](face), task_store=store, agent_card=the_card,
                               request_context_builder=k["CaseContexts"](task_store=store))
    served = Starlette(routes=[*create_agent_card_routes(the_card),
                               *create_jsonrpc_routes(handler, "/", context_builder=k["Callers"](who))])
    served.state.face, served.state.handler, served.state.card, served.state.store = face, handler, the_card, store
    return served


def lane_who(audience: str):
    """The caller on a lane: the verified email (shared/iap.identity: the person's IAP assertion, else the ID token
    minted for the casework service, audience its SELF_URL), its company on the roster and its roles there. A request
    nothing verifies, or an account on no roster, is refused by every rule. Two Firestore reads a request."""
    def who(request) -> dict:
        from shared import iap, roles, tenancy
        try:
            email = str(iap.identity(request.headers, bearer_audience=audience)["email"]).lower()
        except Exception:  # noqa: BLE001 - nothing verified: nobody
            return {}
        try:
            tenant = tenancy.tenant_for(email)
            held = roles.roles_for(tenancy._db(), tenant, email) if tenant else []
        except Exception:  # noqa: BLE001 - an unread roster is no company: every rule refuses
            return {"email": email}
        return {"email": email, "tenant": tenant, "roles": held}
    return who


OFFLINE_BEARER = "offline:"


def offline_token(email: str) -> str:
    """The bearer an account sends to an offline face: its own address, which offline_who() trusts. Never on a lane."""
    return OFFLINE_BEARER + email


def offline_who(roster: dict | None = None):
    """The caller offline: the account its bearer names ("Bearer offline:<email>"), on a roster of the kit's
    evaluation accounts (OFFLINE_ROSTER) or the one given, {email: (tenant, roles)}. An account on no roster has an
    email and no company."""
    known = {email.lower(): (email, entry) for email, entry in (OFFLINE_ROSTER if roster is None else roster).items()}

    def who(request) -> dict:
        auth = request.headers.get("authorization") or ""
        prefix = "Bearer " + OFFLINE_BEARER
        given = auth[len(prefix):].strip() if auth.startswith(prefix) else ""
        if not given:
            return {}
        email, (tenant, held) = known.get(given.lower(), (given.lower(), (None, ())))   # the roster's own spelling
        return {"email": email, "tenant": tenant, "roles": list(held)}
    return who


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="The Case Room's A2A face: its card, or an offline face on 127.0.0.1.")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--card", action="store_true", help="print the agent card as JSON")
    mode.add_argument("--serve", action="store_true",
                      help="serve the face offline on 127.0.0.1: the scripted model, the kit's corpus, OFFLINE_ROSTER")
    p.add_argument("--url", help="the address on the card (default http://127.0.0.1:PORT/a2a/)")
    p.add_argument("--port", type=int, default=8090)
    a = p.parse_args(argv)
    url = a.url or f"http://127.0.0.1:{a.port}/a2a/"
    if a.card:
        print(json.dumps(card_json(url), indent=1))
        return 0
    import uvicorn
    from starlette.applications import Starlette
    from starlette.routing import Mount
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    warnings.filterwarnings("ignore", message="Pydantic serializer warnings", category=UserWarning)
    root = Starlette(routes=[Mount("/a2a", app=app(url=url, who=offline_who(), offline=True))])
    print(f"the offline face: {url} (its card at {url}.well-known/agent-card.json); bearer offline:<an account of "
          f"OFFLINE_ROSTER>", file=sys.stderr)
    uvicorn.run(root, host="127.0.0.1", port=a.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
