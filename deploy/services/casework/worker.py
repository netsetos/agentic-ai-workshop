"""documind-casework's worker: the Case Room's cases, one Pub/Sub message at a time (the Case Room report's Phase 3).

A message names a case and what to do with it, {tenant, case_id, action}: open (run it from the start), resume (a
person answered a seat: go on from the pause) or drain (stop it at its next step). The case's own content - the opener,
the facts, the notes, the seats people answered - is its case file, casework/{case_id} in the default Firestore
database, in the shape of a case of evals/ff_cases.jsonl, written by whoever opened the case. A message never carries
any of it.

ONE DELIVERY, in order (work()):
    1. a drain is recorded on the case's lease and goes no further: the delivery running the case, if one is, stops at
       its next step; a case at rest stays there until a resume
    2. the tenant's casework switch (case_board.casework_mode): off refuses a new case and drains an open one; shadow
       runs a case and hands nothing over; on runs it. A switch that cannot be read is a 503, and Pub/Sub delivers again
    3. the case file: the message's tenant's and this case's, or the case is not run
    4. the lease (leases.py): one delivery a case at a time. Busy is a 503 (the case is where the other delivery leaves
       it when this one comes again); a case that has ended is acknowledged
    5. the board (commands/case_board.Board): a case never run starts (open only); one stopped between steps goes on
       from there; one paused at a seat is resumed with the next answer its case file holds for that seat (THE SEATS,
       below; resume only: an open that finds the pause is a duplicate, and does nothing); one that ended waiting for
       a fact goes on, on a resume, once its case file gives the facts the case asked for (shared/ff_case.py's
       facts_supplied(), the rule DocuMind's own interface holds a fact to before it writes one: a file that changed
       anything else is refused, as a new case). At each step's end the lease is renewed with the case's running
       cost, the case's stage, progress and cost are projected into its queue record, and the drain flag, the switch
       and the delivery's time are read: any of them drains the run there
    6. a board that handed over writes the payroll case once (hand_over(), keyed by the hand-over's own key) while the
       switch is on, whether it has ended or waits for the legal reviewer's ruling on its dispute track, so the wages
       never wait for a ruling; in shadow it writes nothing; off, the write waits for the switch
    7. the lease is let go: idle while the case waits for a person, a fact or a message, done once it has ended. The
       seat it waits at, if any, is written into its case file first (THE SEATS)

THE CLOCK. Pub/Sub waits ACK_DEADLINE_S for a push's answer. A delivery asks for a drain once WORK_BUDGET_S have
passed; the step running then ends within STEP_MAX_S (a role's slice is 100 s of model time at most, case_room.SLICES,
and the chat service's limits cut a turn at about 103 s, services/chat/limits.py); the delivery answers 503 and the
next one goes on from the board. The lease (leases.LEASE_S) is renewed at every step's end.

THE BUDGET holds across deliveries: each delivery's treasurer is granted what the case has left
(case_board.budget_left()), and the lease keeps what was granted and spent.

THE SEARCHES. The scouts search rag-api, which scales to zero: a lane's cold start took 36 to 52 s (10 December 2026),
and a search sent into one fails at RAG_TIMEOUT_S (20 s) as "document retrieval is unavailable", so the scouts came
back empty and the case lead planned again. A live run that may send scouts (a start, a run going on from a step, a
resume at the plan review; SEARCHES) first wakes it: shared/documind_tools.wake(), one GET /health that waits up to
its WAKE_S, inside the delivery's WORK_BUDGET_S. A casework_woke line says what it took. A failed wake-up changes
nothing: the searches try as they always did. A resume at the sign-off or a ruling searches nothing and wakes nothing.

THE SEATS. A case file keeps each seat's answers in a list of its own, named as a case of evals/ff_cases.jsonl names
it (case_seats.FIXTURE): sign_off for the payroll approver, plan_review for the initiator, legal for the legal
reviewer. Every answer the board takes at a seat, accepted or refused, is one of its decisions there, so the next
answer is the first those decisions have not used. When the board waits at a seat, the worker writes what the seat
asks into the case file beside its answers, asks.<that list's name> (ask()): the request as the graph wrote it (for
the sign-off: the statement, the findings, each blocking finding by its id, due_by), how many answers the board has
taken there, and why it refused the last, if it did. DocuMind's own interface reads it there and appends a person's
answer to the list (services/chat/casework_desk.py); once no seat waits, asks is {}. A request holds the statement's
figures, so it is never projected into the queue record, a row or a span.

THE HAND-OVER. The payroll case is shared/cases.py's record: an exit_dues case in the payroll queue, opened at once,
due by the end of the wages clock's day in India, with the signed settlement beside it (shared/cases.py's view
returns it, and the Desk page shows the payroll queue who signed, what is paid now and the statement). Its id is the
hand-over's key,
so the same hand-over written twice is one case. Its case.open event waits in the record's audit_pending, which the
next call that touches the case writes to the audit bucket (cases._flush()): the worker holds no bucket grant.

THE PROJECTION is the "casework" field of the case's queue record, cases/{case_id}, written only when that record is
the tenant's: {stage, step, status, stop, progress, cost, mode, handover, updated_at}. Counts and the board's own
words, never a fact, a quote, a figure or a name; a case the gate paused does not say which class took it. The lease
keeps the same view, so a case with no queue record (the eval set's) is still read. The case routes return it with
the case (shared/cases.py's VIEW), and the Desk page shows its stage and counts. A case that waits for a fact rests at
the stage needs_fact until the case file gives it; one that waits at a seat rests at that seat's stage (SEAT_STAGES).

THE TRACE. Each delivery that runs the board is a case_room.delivery span (case_room.span()), the Case Room's
case_room.<step> spans under it: its action and the model calls and rupees it spent, never a fact, a note or a figure.
main.py's tracing() sends them to Cloud Trace; here, and with no tracer set, they go nowhere.

THE ROWS. One "casework" row a delivery: {tenant, case, action, outcome, stage, mode, attempts, calls, inr,
latency_ms}, with no fact, note, figure or name.

Run here, at Rs 0, on one case of evals/ff_cases.jsonl: the scripted model, the kit's corpus, the board on a SQLite file
and a stand-in store in a JSON file (store.py), so a second run is a second process:
    python services/casework/worker.py --case ff-acme-e3-baseline --board /tmp/board.db --store /tmp/store.json
    python services/casework/worker.py --case ff-acme-e3-baseline --board /tmp/board.db --store /tmp/store.json \\
        --action resume
"""
from __future__ import annotations

import argparse
import base64
import binascii
import json
import logging
import os
import re
import secrets
import sys
import time
from dataclasses import dataclass
from datetime import date, datetime, time as dtime
from pathlib import Path
from typing import Callable

KIT = Path(__file__).resolve().parents[2]
for _p in (str(KIT / "commands"), str(KIT / "services" / "chat"), str(KIT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import case_board  # noqa: E402 - commands/case_board.py, which the Dockerfile copies in; the standard library at import
import case_seats  # noqa: E402 - commands/case_seats.py, the seats' contracts: the standard library only
import leases  # noqa: E402
from shared import cases, ff_case  # noqa: E402

log = logging.getLogger("documind.casework")

PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT", "").strip()
SUBSCRIPTION = "documind-casework-push"
PUSH_ACCOUNT = "documind-caseworkpush-sa"
CASE_FILES = "casework"               # casework/{case_id}: the case file
QUEUE = "cases"                        # shared/cases.py's collection: the projection and the hand-over
SETTINGS = "tenant_settings"
ACTIONS = ("open", "resume", "drain")
ARM = "swarm"                          # the arm the worker runs: one, so a case's board is never another arm's
ACK_DEADLINE_S = 600                   # the push subscription's (terraform/casework.tf) and Cloud Run's timeout
STEP_MAX_S = 110                       # the longest step: a role's slice and the limits' margin, rounded up
WORK_BUDGET_S = 400                    # a delivery asks for a drain after this; it ends within STEP_MAX_S more
MAX_FAILURES = 5                       # deliveries in a row that raised: then the case is acknowledged as failed
MAX_ANSWERS = 8                        # answers one delivery hands the board, seat after seat: a guard, never reached
SEARCHES = ("start", "continue")       # the runs that may send scouts, with a resume at the plan review: THE SEARCHES
SETTINGS_TTL_S = 60                    # tenant_settings, read at most once a minute per tenant (services/chat/desk.py)
TENANT = re.compile(r"[a-z0-9][a-z0-9_-]{0,62}")
CASE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")

LOST = "another delivery took the case over"
ASKED = "a drain was asked for"
OFF = "casework is off for this company"
TIME = "this delivery's time is up: the next delivery goes on from the board"
ENDED = ("handed_over", "rejected", "withdrawn", "stopped", "needs_fact", "unachievable", "paused_gate", "refused")
# The stage of a case that waits at a seat (commands/case_seats.SEATS): the legal reviewer's comes after the pay-now
# hand-over, so its case has been handed over to payroll.
SEAT_STAGES = {"payroll_approver": "awaiting_sign_off", "initiator": "awaiting_plan_review",
               "legal_reviewer": "awaiting_ruling"}
# Every stage a case's view can name (the projection's "stage"): the Desk page words each one
# (services/frontend/desk.py's CASEWORK_STAGES).
STAGES = ("queued", "working", "awaiting_sign_off", "awaiting_plan_review", "awaiting_ruling", "drained",
          "switched_off", "shadow", "failed", "ended") + ENDED


# ----------------------------------------------------------------------------- what a delivery runs with
@dataclass
class Deps:
    db: object                                  # the default Firestore database, or a stand-in (store.py)
    board: object                               # case_board.Board
    settings: Callable[[str], dict]             # tenant_settings/{tenant}: Settings below
    clock: Callable[[], float] = time.monotonic


class Settings:
    """tenant_settings/{tenant}, read at most once every ttl_s per tenant in this process (desk.settings()'s rule). A
    read that fails raises: casework_mode() turns it into what the caller says."""

    def __init__(self, db, ttl_s: float = SETTINGS_TTL_S, clock: Callable[[], float] = time.monotonic):
        self.db, self.ttl_s, self.clock, self._seen = db, ttl_s, clock, {}

    def __call__(self, tenant: str) -> dict:
        hit = self._seen.get(tenant)
        if hit and self.clock() - hit[0] < self.ttl_s:
            return hit[1]
        snap = self.db.collection(SETTINGS).document(tenant).get()
        doc = (snap.to_dict() or {}) if snap.exists else {}
        self._seen[tenant] = (self.clock(), doc)
        return doc


# ----------------------------------------------------------------------------- the push
def message_of(envelope) -> dict | None:
    """The case message in a push envelope, checked field by field: {tenant, case_id, action} and nothing else, or
    None when it is not one the casework publishes."""
    data = ((envelope or {}).get("message") or {}).get("data") if isinstance(envelope, dict) else None
    try:
        p = json.loads(base64.b64decode(data or "", validate=True))
    except (ValueError, binascii.Error, UnicodeDecodeError, TypeError):
        return None
    if not isinstance(p, dict) or set(p) != {"tenant", "case_id", "action"} or p["action"] not in ACTIONS:
        return None
    if not (isinstance(p["tenant"], str) and TENANT.fullmatch(p["tenant"])
            and isinstance(p["case_id"], str) and CASE_ID.fullmatch(p["case_id"])):
        return None
    return {"tenant": p["tenant"], "case_id": p["case_id"], "action": p["action"]}


def handle(raw: bytes, deps: Deps, project: str = PROJECT) -> tuple[int, dict]:
    """One push, after main.py checked its token: the envelope from the casework's own subscription (else a 401), its
    message (one it cannot read is acknowledged and never retried: it is not the casework's), then work()."""
    try:
        envelope = json.loads(raw or b"{}")
    except (ValueError, UnicodeDecodeError):
        envelope = None
    if not isinstance(envelope, dict) or envelope.get("subscription") != \
            f"projects/{project}/subscriptions/{SUBSCRIPTION}":
        row = {"event": "casework_refused", "reason": "wrong_subscription"}
        log.warning(json.dumps(row))
        return 401, row
    msg = message_of(envelope)
    if msg is None:
        row = {"event": "casework", "tenant": None, "case": None, "action": None, "outcome": "bad_message",
               "stage": None, "mode": None, "attempts": 0, "calls": 0, "inr": 0.0, "latency_ms": 0}
        log.warning(json.dumps(row))
        return 204, row
    return work(msg, deps)


# ----------------------------------------------------------------------------- the case file and the view
def read_case(db, tenant: str, case_id: str) -> tuple[dict | None, str]:
    """(the case, "read"), or (None, why): no case file, another tenant's, another case's, or not a case at all."""
    snap = db.collection(CASE_FILES).document(case_id).get()
    if not snap.exists:
        return None, "no_case"
    doc = snap.to_dict() or {}
    if doc.get("tenant") != tenant:
        return None, "not_this_tenant"
    if doc.get("id") not in (None, case_id):
        return None, "not_this_case"
    if not isinstance(doc.get("opened_by"), dict) or not isinstance(doc.get("facts"), dict):
        return None, "not_a_case"
    return {**doc, "id": case_id}, "read"


def _stop(values: dict):
    """The board's stop, as the queue may read it: a case the gate paused does not say which class took it."""
    if values.get("status") == "paused_gate":
        return "the gate took a note: the case waits for People Ops, its clocks still running"
    return values.get("stop")


def view_of(values: dict, stage: str, step: str | None = None) -> dict:
    """The case as the queue reads it: its stage, the step it last finished, the board's status and stop, and how far
    it has come, in counts. No fact, quote, figure or name."""
    steps = (values.get("plan") or {}).get("steps") or []
    finds = {f for s in steps if s.get("step") == "scout" for f in s.get("find") or ()}
    lines = set(next((s.get("lines") or [] for s in steps if s.get("step") == "reckon"), []))
    found = {e.get("claim") for e in values.get("evidence") or ()}
    worked = {d.get("line") for d in values.get("derivations") or ()}
    return {"stage": stage, "step": step, "status": values.get("status"), "stop": _stop(values),
            "progress": {"finds": [len(found & finds), len(finds)], "lines": [len(worked & lines), len(lines)],
                         "clocks": len(values.get("clocks") or []), "points": len(values.get("points") or []),
                         "findings": len(values.get("findings") or []),
                         "decisions": len(values.get("decisions") or []),
                         "refused_writes": sum(1 for e in values.get("events") or () if not e.get("ok"))}}


def project(db, tenant: str, case_id: str, view: dict) -> bool:
    """The view as the "casework" field of the case's queue record, cases/{case_id}, when that record is the tenant's:
    the projection never makes a record and never touches another tenant's. True when it was written."""
    ref = db.collection(QUEUE).document(case_id)

    @leases._transactional
    def _tx(tx) -> bool:
        snap = ref.get(transaction=tx)
        rec = (snap.to_dict() or {}) if snap.exists else None
        if not rec or rec.get("tenant") != tenant:
            return False
        tx.update(ref, {"casework": {**view, "updated_at": leases._now()}})
        return True

    return _tx(db.transaction())


# ----------------------------------------------------------------------------- the seats
def seat_waiting(st: dict) -> str | None:
    """The seat a board waits at: the "seat" its pause's request names (commands/case_seats.request()), or None."""
    req = (st.get("waiting") or [None])[0]
    return req.get("seat") if isinstance(req, dict) else None


def answers_for(case: dict, seat: str | None) -> list:
    """A seat's answers in the case file: the list named for it (case_seats.FIXTURE: sign_off, plan_review, legal)."""
    return list(((case.get("seats") or {}).get(case_seats.FIXTURE.get(seat or "", ""))) or [])


def used_at(values: dict, seat: str | None) -> int:
    """How many answers the board has taken at a seat: each, accepted or refused, is one of its decisions there."""
    return sum(1 for d in values.get("decisions") or () if d.get("seat") == seat)


def asks_of(st: dict) -> dict:
    """What the case file says the board asks (THE SEATS): {} when no seat waits, else the seat's list name -> {seat,
    request, used, refused}. The request goes through JSON, so it holds only what Firestore stores."""
    seat = seat_waiting(st)
    if seat not in case_seats.FIXTURE:
        return {}
    taken = [d for d in st["values"].get("decisions") or () if d.get("seat") == seat]
    refused = taken[-1].get("why") if taken and not taken[-1].get("accepted") else None
    return {case_seats.FIXTURE[seat]: {"seat": seat, "request": json.loads(json.dumps(st["waiting"][0], default=str)),
                                       "used": len(taken), "refused": refused}}


def ask(db, case: dict, asks: dict) -> bool:
    """The seat the board waits at, into the case file beside its answers (casework/{case_id}.asks), or {} once none
    waits. Written only when it changed, and as one field: the answers a person appends beside it are never touched.
    True when written."""
    if asks == (case.get("asks") or {}):
        return False
    db.collection(CASE_FILES).document(case["id"]).update({"asks": asks})
    return True


def totals(before: dict, ctx: dict | None) -> dict:
    """The case's model calls, rupees and granted slices so far: the lease's, and this delivery's treasurer's."""
    now = ctx["treasurer"].spent() if ctx else {}
    spent, granted = before.get("spent") or {}, before.get("granted") or {}
    return {"spent": {"calls": int(spent.get("calls") or 0) + int(now.get("calls") or 0),
                      "inr": round(float(spent.get("inr") or 0) + float(now.get("inr") or 0), 6),
                      "rag_inr": round(float(spent.get("rag_inr") or 0) + float(now.get("rag_inr") or 0), 6)},
            "granted": {k: float(granted.get(k) or 0) + float((now.get("granted") or {}).get(k) or 0)
                        for k in ("calls", "inr", "seconds")}}


# ----------------------------------------------------------------------------- the hand-over
def payroll_case(case: dict, record: dict, now: datetime) -> dict:
    """The hand-over as the case queue's record (shared/cases.py's fields): an exit_dues case in the payroll queue,
    opened at once and keyed by the hand-over's own key, raised by the person who opened the F&F case, due by the end
    of the wages clock's day in India with the clock's section as its basis, and the signed settlement beside it.
    Its case.open event waits in audit_pending for the next call that touches the case."""
    clocks = record.get("clocks") or []
    wages = next((c for c in clocks if c.get("clock") == "wages_due"), None)
    due = (datetime.combine(date.fromisoformat(str(wages["due"])), dtime(23, 59, 59), tzinfo=cases.IST)
           if wages else None)
    lwd = (case.get("facts") or {}).get("last_working_day")
    flags = cases.exit_flags(date.fromisoformat(str(lwd)), now.astimezone(cases.IST).date()) if lwd else []
    return {"case_id": record["key"], "tenant": case["tenant"], "requester": str(case["opened_by"]["email"]).lower(),
            "case_type": "exit_dues", "queue": "payroll", "unit": None, "chosen_contacts": [], "status": "open",
            "source": "casework", "via": "casework", "created_at": now, "opened_at": now, "status_at": now,
            "due_at": due, "sla_basis": wages.get("cites") if wages else None, "route_trace": None,
            "route_tried": None, "partial_answer_citations": [], "summary": None, "statutory_flags": flags,
            "question_sha256": None, "people_ops_opt_in": False, "token_sha256": None, "audit_open": None,
            "audit_pending": [{"pid": secrets.token_hex(8), "action": "case.open",
                               "meta": {"status": "open", "source": "casework", "via": "casework"},
                               "claimed_at": None}],
            "last_working_day": lwd,
            "settlement": {"from_case": case["id"], "statement": record.get("statement"),
                           "pay_now": list(record.get("pay_now") or []), "dispute": list(record.get("dispute") or []),
                           "clocks": clocks, "points": list(record.get("points") or []),
                           "signed_by": record.get("signed_by")}}


def hand_over(db, case: dict, record: dict, now: datetime | None = None) -> tuple[dict, bool]:
    """Write the payroll case once: cases/{the hand-over's key}, in a transaction. The same key again - a step run
    again, a delivery again - returns the first record and writes nothing (False). A hand-over is the case tenant's,
    signed, and keyed by 32 hex digits (shared/cases.py's id), or it is refused."""
    key = str(record.get("key") or "")
    if not cases.ID.match(key) or record.get("tenant") != case["tenant"] or not record.get("signed_by"):
        raise ValueError("a hand-over is the case tenant's, signed by a person, and keyed by 32 hex digits")
    ref, now = db.collection(QUEUE).document(key), now or leases._now()

    @leases._transactional
    def _tx(tx) -> tuple[dict, bool]:
        snap = ref.get(transaction=tx)
        if snap.exists:
            first = snap.to_dict() or {}
            if first.get("tenant") != case["tenant"]:
                raise ValueError("a payroll case of another company holds this key")
            return first, False
        rec = payroll_case(case, record, now)
        tx.set(ref, rec)
        return rec, True

    return _tx(db.transaction())


# ----------------------------------------------------------------------------- one delivery
def work(msg: dict, deps: Deps) -> tuple[int, dict]:
    """One case message, as the module's docstring orders it: (the HTTP status Pub/Sub reads, the row)."""
    t0 = deps.clock()
    tenant, case_id, action = msg["tenant"], msg["case_id"], msg["action"]
    key = case_board.case_key(tenant, case_id)
    row = {"event": "casework", "tenant": tenant, "case": case_id, "action": action, "outcome": None, "stage": None,
           "mode": None, "attempts": 0, "calls": 0, "inr": 0.0, "latency_ms": 0}

    def answer(status: int, outcome: str, stage: str | None = None) -> tuple[int, dict]:
        row.update(outcome=outcome, stage=stage, latency_ms=int((deps.clock() - t0) * 1000))
        log.info(json.dumps(row))
        return status, row

    if action == "drain":
        before = leases.drain(key, tenant, case_id, ASKED, deps.db)
        if before.get("state") == "done":
            return answer(204, "done", (before.get("view") or {}).get("stage"))
        if before.get("state") == "working":
            return answer(204, "drain_asked", (before.get("view") or {}).get("stage"))
        project(deps.db, tenant, case_id, {**(before.get("view") or {}), "stage": "drained", "stop": ASKED})
        return answer(204, "drained", "drained")

    mode = case_board.casework_mode(tenant, deps.settings, unread=None)
    row["mode"] = mode
    if mode is None:
        return answer(503, "switch_unread")
    case, why = read_case(deps.db, tenant, case_id)
    if case is None:
        return answer(204, why)
    owner = secrets.token_hex(8)
    lease = leases.take(key, tenant, case_id, owner, deps.db)
    row["attempts"] = lease["attempts"]
    if lease["state"] == "done":
        return answer(204, "done", (lease["record"].get("view") or {}).get("stage"))
    if lease["state"] == "busy":
        return answer(503, "busy")
    rec = lease["record"]
    try:
        status, outcome, stage = _carry(action, case, mode, rec, key, owner, deps, t0, row)
    except Exception as e:  # noqa: BLE001 - a failed delivery is retried, and after MAX_FAILURES acknowledged
        log.warning(json.dumps({"event": "casework_error", "tenant": tenant, "case": case_id,
                                "error": type(e).__name__}))
        failures = int(rec.get("failures") or 0) + 1
        stage = "failed" if failures >= MAX_FAILURES else (rec.get("view") or {}).get("stage")
        view = {**(rec.get("view") or {}), "stage": stage}
        leases.release(key, owner, "idle", {"failures": failures, "view": view}, deps.db)
        if failures >= MAX_FAILURES:
            project(deps.db, tenant, case_id, view)
            return answer(204, "failed", "failed")
        return answer(503, "error", stage)
    return answer(status, outcome, stage)


def wake_api(tenant: str, case_id: str) -> dict:
    """THE SEARCHES: rag-api woken before a run that may send scouts, and a casework_woke line with what it took."""
    from shared import documind_tools                        # the image's shared/, which the scouts' retrieve_desk calls
    woke = documind_tools.wake()
    log.info(json.dumps({"event": "casework_woke", "tenant": tenant, "case": case_id, **woke}))
    return woke


def _carry(action: str, case: dict, mode: str, rec: dict, key: str, owner: str, deps: Deps, t0: float,
           row: dict) -> tuple[int, str, str]:
    """Steps 5 to 7 of a delivery holding the lease: (status, outcome, stage)."""
    import case_room                                         # commands/case_room.py, which the Dockerfile copies in
    tenant, case_id, db = case["tenant"], case["id"], deps.db
    st = deps.board.state(tenant, case_id)
    values = st["values"]
    started, ended = bool(values), bool(st["values"]) and not st["next"] and not st["waiting"]
    drained = rec.get("drain")
    if action == "resume" and drained:
        leases.renew(key, owner, {"drain": None}, db)       # a resume is a person's or an operator's: go on
        drained = None
    ctx = None

    def let_go(state: str, stage: str, view: dict | None = None, seen: str | None = None, **more) -> None:
        """Let go of the lease as idle or done, with the seat the board waits at written into the case file and the
        view projected first: seen is the switch as last read."""
        sums = totals(rec, ctx)
        view = {**(view or view_of(values, stage)), "stage": stage, "mode": seen or mode, "cost": sums["spent"],
                "handover": more.get("handover", rec.get("handover"))}
        ask(db, case, asks_of(st))
        project(db, tenant, case_id, view)
        leases.release(key, owner, state, {"view": view, **sums, "failures": 0, **more}, db)

    if ended and values.get("status") != "needs_fact":
        return _finish(case, values, deps, let_go)
    if mode == "off":
        stage = "needs_fact" if ended else "drained" if started else "switched_off"
        let_go("idle", stage)
        return 204, "drained_off" if started else "refused_off", stage
    if drained:
        let_go("idle", "needs_fact" if ended else "drained")
        return 204, "drained", "needs_fact" if ended else "drained"
    seat = seat_waiting(st)
    answers, used = answers_for(case, seat), used_at(values, seat)      # the seat's own answers, and those it took
    if ended:                                                # a fact missing: the board waits, at rest, for it
        supplied, why = ff_case.facts_supplied(values.get("case") or {}, case)
        if why:
            log.warning(json.dumps({"event": "casework_refused", "tenant": tenant, "case": case_id,
                                    "reason": "facts_changed"}))
        if action != "resume" or not supplied:
            let_go("idle", "needs_fact")
            return 204, "refused_facts" if why else "waiting" if action == "resume" else "skipped", "needs_fact"
        how, value = "supply", supplied
    elif st["waiting"]:
        if action != "resume" or used >= len(answers):
            if handed(values):                               # handed over, a ruling awaited: the write is due
                return _handing_over(case, values, deps, let_go, "idle", SEAT_STAGES.get(seat, "awaiting_sign_off"))
            stage = SEAT_STAGES.get(seat, "awaiting_sign_off")
            let_go("idle", stage)
            return 204, "waiting" if action == "resume" else "skipped", stage
        how, value = "resume", answers[used]
    elif not started:
        if action != "open":
            let_go("idle", "queued")
            return 204, "not_open", "queued"
        how, value = "start", None
    else:
        how, value = "continue", None

    ctx = deps.board.context(case, rec.get("granted"), settings=deps.settings)
    if ctx.get("live") and (how in SEARCHES or (how == "resume" and seat == "initiator")):
        wake_api(tenant, case_id)                            # THE SEARCHES: rag-api awake before a scout searches it

    def on_step(board: dict, nodes: list) -> str | None:
        """A step's end: the lease renewed with the running totals, the projection, then the reasons to drain."""
        sums = totals(rec, ctx)
        view = {**view_of(board, "working", nodes[-1]), "mode": mode, "cost": sums["spent"],
                "handover": rec.get("handover")}
        held = leases.renew(key, owner, {"view": view, **sums}, db)
        if held is None:
            return LOST
        project(db, tenant, case_id, view)
        if held.get("drain"):
            return ASKED
        if case_board.casework_mode(tenant, deps.settings, unread=mode) == "off":
            return OFF
        if deps.clock() - t0 >= WORK_BUDGET_S:
            return TIME
        return None

    with case_room.span("delivery", ARM) as sp:             # the steps' spans under it: one trace a delivery
        for _ in range(MAX_ANSWERS):
            result, why = deps.board.run(case, ctx, how, value, on_step=on_step)
            st = deps.board.state(tenant, case_id)
            values = st["values"]
            if result != "ran" or how != "resume" or not st["waiting"]:
                break
            nxt = seat_waiting(st)                           # a refused answer and the next, or the next seat's answer
            more, now = answers_for(case, nxt), used_at(values, nxt)
            if now >= len(more) or (nxt == seat and now <= used):
                break                                        # nothing left for that seat, or it took nothing just now
            seat, used, value = nxt, now, more[now]
        spent = ctx["treasurer"].spent()
        if sp is not None:
            sp.set_attribute("casework.action", action)
            sp.set_attribute("case_room.model_calls", int(spent.get("calls") or 0))
            sp.set_attribute("case_room.inr", round(float(spent.get("inr") or 0), 6))
    row.update(calls=int(spent.get("calls") or 0), inr=round(float(spent.get("inr") or 0), 6))
    if result == "drained":
        if why == LOST:
            return 204, "lost", "working"                    # the lease is another delivery's now: left to it
        if why == TIME:                                      # Pub/Sub delivers again, and that delivery goes on
            let_go("idle", "working", view={**view_of(values, "working"), "stop": why})
            return 503, "continues", "working"
        let_go("idle", "drained", view={**view_of(values, "drained"), "stop": why})
        return 204, "drained", "drained"
    if st["waiting"]:
        stage = SEAT_STAGES.get(seat_waiting(st), "awaiting_sign_off")
        if handed(values):                                   # the pay-now track handed over, a ruling awaited
            return _handing_over(case, values, deps, let_go, "idle", stage)
        let_go("idle", stage)
        return 204, "waiting", stage
    if st["next"]:                                           # stopped between steps with no drain: run it again
        let_go("idle", "working")
        return 503, "continues", "working"
    return _finish(case, values, deps, let_go)


def handed(values: dict) -> bool:
    """The board handed over: its pay-now track is the payroll queue's, whether or not a seat waits after it."""
    return values.get("status") == "handed_over" and bool(values.get("handover"))


def _finish(case: dict, values: dict, deps: Deps, let_go) -> tuple[int, str, str]:
    """An ended board: the hand-over written (_handing_over()) and the lease done, or the case's own end."""
    if values.get("status") == "needs_fact":                 # a fact missing: the case waits for it, not done
        let_go("idle", "needs_fact")
        return 204, "needs_fact", "needs_fact"
    if handed(values):
        return _handing_over(case, values, deps, let_go, "done", "handed_over")
    stage = values.get("status") if values.get("status") in ENDED else "ended"
    let_go("done", stage)
    return 204, stage, stage


def _handing_over(case: dict, values: dict, deps: Deps, let_go, state: str, stage: str) -> tuple[int, str, str]:
    """The board's hand-over into the payroll queue while the switch is on (read again here: a switch turned off
    during the run holds the write, and a read that fails holds it too), nothing written in shadow, then the lease let
    go as `state`: done for an ended board, idle for one that waits at the legal reviewer's seat after it (its stage
    says so)."""
    record = values["handover"]
    seen = case_board.casework_mode(case["tenant"], deps.settings, unread="off")
    if seen == "on":
        _, fresh = hand_over(deps.db, case, record)
        let_go(state, stage, seen=seen, handover={"key": record["key"], "written": True})
        return 204, "handed_over" if fresh else "handed_over_before", stage
    if seen == "shadow":
        let_go(state, "shadow", seen=seen, handover={"key": record["key"], "written": False})
        return 204, "shadow", "shadow"
    let_go("idle", "drained", view={**view_of(values, "drained"), "stop": OFF}, seen=seen)
    return 204, "held_off", "drained"


# ----------------------------------------------------------------------------- run here, at Rs 0
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="The casework worker on one case of evals/ff_cases.jsonl, here: the "
                                            "scripted model, the kit's corpus, a SQLite board and a stand-in store. "
                                            "Rs 0.")
    p.add_argument("--case", default="ff-acme-e3-baseline", help="a case id of evals/ff_cases.jsonl")
    p.add_argument("--action", default="open", choices=ACTIONS)
    p.add_argument("--board", help="the board's SQLite file (none: kept in memory, gone when this run ends)")
    p.add_argument("--store", help="the stand-in store's JSON file (none: kept in memory)")
    p.add_argument("--mode", choices=case_board.MODES, help="set the tenant's casework switch (on when unset)")
    a = p.parse_args(argv)
    import warnings
    from contextlib import ExitStack
    import case_room
    import store as local
    warnings.filterwarnings("ignore", message="Pydantic serializer warnings", category=UserWarning)
    logging.disable(logging.CRITICAL)
    db = local.LocalStore(a.store)
    case = case_room.case_by_id(a.case)
    tenant = case["tenant"]
    if db.doc(f"{CASE_FILES}/{a.case}") is None:
        db.collection(CASE_FILES).document(a.case).set(case)
    if a.mode or db.doc(f"{SETTINGS}/{tenant}") is None:
        db.collection(SETTINGS).document(tenant).set({case_board.SWITCH: a.mode or "on"}, merge=True)
    with ExitStack() as stack:
        deps = Deps(db, case_board.Board(case_board.checkpointer(a.board, stack), ARM), Settings(db, ttl_s=0))
        status, row = work({"tenant": tenant, "case_id": a.case, "action": a.action}, deps)
    lease = db.doc(f"{leases.COLLECTION}/{case_board.case_key(tenant, a.case)}") or {}
    view = lease.get("view") or {}
    progress = view.get("progress") or {}
    print(f"{a.case} ({tenant}), {a.action}: {status} {row['outcome']}, stage {view.get('stage') or row['stage']}"
          f" (switch {row['mode']})")
    if progress:
        print(f"  finds {progress['finds'][0]}/{progress['finds'][1]}, lines {progress['lines'][0]}/"
              f"{progress['lines'][1]}, clocks {progress['clocks']}, points {progress['points']}, findings "
              f"{progress['findings']}, decisions {progress['decisions']}, refused writes {progress['refused_writes']}")
    spent = lease.get("spent") or {}
    print(f"  {spent.get('calls', 0)} model calls so far, Rs {spent.get('inr', 0.0):.4f} (the script's tokens at list "
          f"price: nothing is billed); the lease {lease.get('state')}, deliveries {lease.get('attempts', 0)}")
    handover = lease.get("handover") or {}
    if handover.get("written"):
        payroll = db.doc(f"{QUEUE}/{handover['key']}") or {}
        due = payroll.get("due_at")
        print(f"  handed over to payroll as cases/{handover['key']}"
              + (f", due by the end of {due.day} {due:%B %Y} in India" if isinstance(due, datetime) else "")
              + f", signed by {(payroll.get('settlement') or {}).get('signed_by')}")
    elif handover:
        print(f"  shadow: hand-over {handover['key']} not written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
