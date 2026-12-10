"""The Case Room's two human steps in DocuMind's own interface (after Module 10): a payroll person starts the Case Room
on a leaver's exit-dues case from the facts they confirm, and a second payroll person signs the statement it drafts, or
sends it back with a reason. The case routes call it (services/chat/desk.py), and the Desk page shows it
(services/frontend/desk.py):

    GET  /v1/cases/{id}/casework        view(): the Case Room's side of one exit-dues case, for the payroll queue's
                                        readers (payroll, people_ops): the switch, who started it and with which facts,
                                        and, while the sign-off waits, what it asks - the statement, the findings, each
                                        blocking finding by its id, the date it is due by
    POST /v1/cases/{id}/casework        start(): a payroll person starts it with the facts they confirm
    POST /v1/cases/{id}/casework/sign   sign(): a second payroll person approves or rejects the statement

THE PERSON is the one the route verified (the IAP assertion the UI forwards: desk._who()); the opener and the signer
are never a field of a request, and their roles are the roster's (shared/roles.roles_for) when they act. The person a
case is about neither starts nor signs it.

START. The case is the tenant's exit_dues case in the payroll queue, open, acknowledged or in progress, and not the
Case Room's own hand-over; the person holds payroll; the tenant's casework switch is on (tenant_settings.casework, read
as commands/case_board.casework_mode() reads it). The facts are typed (desk.CaseworkFacts), of their kinds
(shared/ff_case.fact_errors) and complete (ff_case.unconfirmed(): every fact a line needs among them), so a case started
here never stops for a fact the form could have asked. One transaction writes the case file and the case's audit event
(case.update, by the queue: shared/cases.py writes it to the bucket); then {tenant, case_id, action: open} is published,
and the case's queue record says the Case Room has it ("queued") until the worker's own view replaces it. The case file
is casework/{id}, the worker's input (services/casework/worker.py), in the shape of a case of evals/ff_cases.jsonl:

    {id, tenant, opened_by: {email, roles, tenant}, facts (no proposal), said, seats: {sign_off: []}, source, opened_at}

said holds the leaver's own words, the case's summary, as the employee's note, so the Case Room's gate reads them before
any model does (shared/desk_rules.gate): a POSH or grievance disclosure pauses the case for People Ops. One case file a
case: a second press with the same facts by the same person publishes the open again while the worker has not taken the
case up (a publish that failed is retried that way); any other is 409, because a correction is a new case.

SIGN. The board waits at the payroll approver's seat (the case file's asks.sign_off, which the worker writes), no answer
waits for it already, and the switch is not off. The answer, {email, tenant, roles, decision, reason, acknowledged,
answered_at}, is stamped here (answered_at in India's time, as the seat's due_by is an Indian date) and checked here by
the board's own rule, commands/case_seats.refuse(), against the request the board asked with: a payroll person of the
case's company, never the person who opened it, who approves only with every blocking finding acknowledged by its id,
and gives a reason with every rejection. One transaction appends it to seats.sign_off with the case's audit event, then
{tenant, case_id, action: resume} is published; the board checks the answer again when it resumes. The same answer
pressed again publishes the resume again; another answer while one waits is 409, and the resume is sent again.

THE MESSAGE goes to the documind-casework topic over REST (Pub/Sub's topics.publish, as services/gchat/post.py
publishes), as documind-chat-sa, the one account terraform/casework.tf lets publish there. It holds the tenant, the case
and the action, nothing else. A publish that fails is a 503, and what was written stays: the next press sends it.

THE ROWS. One "casework_desk" row a start or sign-off: the tenant, the case, the action, the outcome and, for a
sign-off, the decision. Never a fact, a figure, a reason or a name.
"""
from __future__ import annotations

import base64
import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from shared import cases, desk_law, ff_calendar, ff_case

log = logging.getLogger("documind.chat.casework")

TOPIC = "documind-casework"                    # terraform/casework.tf's work topic
PUBSUB_API = "https://pubsub.googleapis.com/v1"
PUBSUB_SCOPE = "https://www.googleapis.com/auth/pubsub"
PUBLISH_TIMEOUT_S = 5
CASE_FILES = "casework"                        # services/casework/worker.CASE_FILES
SWITCH, MODES = "casework", ("off", "shadow", "on")     # commands/case_board.SWITCH and MODES
SIGN_OFF, SEAT = "sign_off", "payroll_approver"         # the seat's list of answers (commands/case_seats.FIXTURE)
PAYROLL = "payroll"                            # who starts a case here and who signs it (case_seats.SEATS)
READERS = desk_law.QUEUES["payroll"]["read"]   # payroll and people_ops: the payroll queue's readers
SAME = ("email", "decision", "reason", "acknowledged")  # what makes a press the same answer again
SHOWN = ("asks", "decisions", "due_by", "statement", "findings", "points", "tracks", "advocacy", "blocking")
_SESSION: dict = {}


# ---------------------------------------------------------------- the switch, the case and the case file
def mode(doc) -> str:
    """The tenant's casework switch as commands/case_board.casework_mode() reads tenant_settings: off, shadow or on,
    and anything else off."""
    m = str(doc.get(SWITCH) or "off").strip().lower() if isinstance(doc, dict) else "off"
    return m if m in MODES else "off"


def _seats():
    """commands/case_seats.py, the seats' contracts (the standard library only). The chat image copies it beside the
    service (services/chat/Dockerfile); in deploy/ it sits in commands/, beside services/."""
    try:
        import case_seats
    except ImportError:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "commands"))
        import case_seats
    return case_seats


def _ours(rec: dict) -> None:
    """A case the Case Room carries: an exit-dues case of the payroll queue, and not its own hand-over."""
    if rec.get("case_type") != "exit_dues" or rec.get("queue") != "payroll":
        raise cases.CaseError(409, "the Case Room carries exit-dues cases of the payroll queue only")
    if rec.get("source") == "casework":
        raise cases.CaseError(409, "this case is the Case Room's own hand-over: it carries the signed settlement")


def _file(db, case_id: str, tenant: str, tx=None) -> dict | None:
    """The case's case file, when it is this tenant's."""
    snap = db.collection(CASE_FILES).document(case_id).get(transaction=tx)
    doc = (snap.to_dict() or {}) if snap.exists else None
    return doc if doc is not None and doc.get("tenant") == tenant else None


def _opener(file: dict | None) -> str:
    return str(((file or {}).get("opened_by") or {}).get("email") or "").lower()


def _waiting(file: dict | None) -> tuple[dict | None, list]:
    """(what the sign-off asks, or None when the board does not wait there; the answers it has not taken yet)."""
    asked = ((file or {}).get("asks") or {}).get(SIGN_OFF)
    if not isinstance(asked, dict):
        return None, []
    answers = list(((file or {}).get("seats") or {}).get(SIGN_OFF) or [])
    return asked, answers[int(asked.get("used") or 0):]


def facts_of(given: dict) -> dict:
    """The facts as the case file keeps them (shared/ff_case.FACTS' kinds): a date as YYYY-MM-DD, the state as the
    holiday calendar spells it, nothing for a fact not given, and no proposal (the Desk takes none yet)."""
    out = {}
    for k, v in (given or {}).items():
        if v is None:
            continue
        out[k] = v.isoformat() if hasattr(v, "isoformat") else v
    if "state" in out:
        named = ff_calendar.state_of(out["state"])
        if named is None:
            raise cases.CaseError(422, f"state: one of {', '.join(ff_calendar.STATES)}, whose holidays the kit holds")
        out["state"] = named
    return {**out, "proposed": []}


def _refusals(facts: dict) -> list[str]:
    """Why these facts cannot start a case: not of their kinds, a fact the case needs missing, or one given that the
    case's kind does not take (an acknowledgement's date on no resignation, a term's expiry on no fixed term)."""
    why = ff_case.fact_errors(facts)
    why += [f"{k} is needed" for k in ff_case.unconfirmed(facts)]
    if facts.get("ack_date") is not None and facts.get("event") != "resignation":
        why.append("ack_date is a resignation's only")
    if facts.get("term_expired") is not None and facts.get("fixed_term") is not True:
        why.append("term_expired is a fixed term's only")
    return why


def _event(rec: dict, done: str) -> list[dict]:
    """The case's audit_pending with its case.update for a Case Room step (shared/cases.py: the actor is the case's
    reference, never an email)."""
    return cases._pending(rec, "case.update", {"status": rec.get("status"), "by": "queue", "casework": done})


def _row(action: str, tenant: str, case_id: str, outcome: str, decision: str | None = None) -> None:
    log.info(json.dumps({"event": "casework_desk", "action": action, "tenant": tenant, "case": case_id,
                         "outcome": outcome, "decision": decision}))


# ---------------------------------------------------------------- the message
def _session():
    """The service's own credentials for Pub/Sub, through google-auth, made once for the process."""
    if "s" not in _SESSION:
        import google.auth
        from google.auth.transport.requests import AuthorizedSession
        creds, _ = google.auth.default(scopes=[PUBSUB_SCOPE])
        _SESSION["s"] = AuthorizedSession(creds)
    return _SESSION["s"]


def publish(tenant: str, case_id: str, action: str, session=None) -> str:
    """One case message, {tenant, case_id, action}, to the casework topic: its message id. A publish that does not go
    through is a 503, which the next press retries."""
    project = os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    data = base64.b64encode(json.dumps({"tenant": tenant, "case_id": case_id, "action": action},
                                       separators=(",", ":")).encode("utf-8")).decode("ascii")
    try:
        resp = (session or _session()).post(f"{PUBSUB_API}/projects/{project}/topics/{TOPIC}:publish",
                                            json={"messages": [{"data": data}]}, timeout=PUBLISH_TIMEOUT_S)
    except Exception:  # noqa: BLE001 - not sent: the case file or the answer stays, and the next press sends it
        resp = None
    if resp is None or not 200 <= resp.status_code < 300:
        _row({"open": "start", "resume": "sign"}.get(action, action), tenant, case_id, "publish_failed")
        raise cases.CaseError(503, "the Case Room could not be reached just now: what you sent is kept, press again "
                                   "in a minute to send it")
    try:
        return str((resp.json().get("messageIds") or [""])[0])
    except Exception:  # noqa: BLE001 - sent; the id is only for the log
        return ""


def _queued(db, case_id: str, tenant: str, switch: str, now: datetime) -> None:
    """The queue record says the Case Room has the case, until the worker's first view replaces it: written only
    while no view is there, so it never hides the worker's."""
    fs, ref = cases._fs(), cases._ref(db, case_id)

    @fs.transactional
    def _tx(tx):
        snap = ref.get(transaction=tx)
        rec = (snap.to_dict() or {}) if snap.exists else {}
        if rec.get("tenant") == tenant and not rec.get("casework"):
            tx.update(ref, {"casework": {"stage": "queued", "mode": switch, "updated_at": now}})

    _tx(db.transaction())


# ---------------------------------------------------------------- the three routes
def view(db, tenant: str, email: str, held, case_id: str, doc) -> dict:
    """The Case Room's side of one case for the payroll queue's readers: the switch, who started it, the facts they
    confirmed, and the sign-off's request while the board waits for it, with what this reader may do."""
    email, held = (email or "").lower(), set(held or ())
    rec = cases.read(db, case_id, tenant, email, held)           # 404 unless the reader may read the case
    if not held & set(READERS):
        raise cases.CaseError(403, "the Case Room's side of a case is the payroll queue's")
    _ours(rec)
    switch, file = mode(doc), _file(db, case_id, tenant)
    asked, waiting = _waiting(file)
    opener, request = _opener(file), (asked or {}).get("request") or {}
    leaver = rec.get("requester") == email
    seat = None
    if asked is not None:
        seat = {k: request.get(k) for k in SHOWN}
        seat["refused"] = asked.get("refused")
    return {"case_id": case_id, "email": email, "tenant": tenant, "switch": switch, "started": file is not None,
            "opened_by": opener or None, "opened_by_you": bool(opener) and opener == email,
            "facts": {k: v for k, v in (file.get("facts") or {}).items() if k != "proposed"} if file else None,
            "can_start": (file is None and PAYROLL in held and switch == "on" and not leaver
                          and rec.get("status") in cases.ACTIVE),
            "seat": seat, "pending": bool(waiting),
            "can_sign": (asked is not None and PAYROLL in held and bool(opener) and opener != email and not leaver
                         and not waiting and switch != "off")}


def start(db, tenant: str, email: str, held, case_id: str, facts: dict, doc, now: datetime | None = None,
          session=None) -> dict:
    """Start the Case Room on the case with the facts the person confirmed (START, above). Returns the case file."""
    email, held, now = (email or "").lower(), sorted(set(held or ())), now or datetime.now(timezone.utc)
    if PAYROLL not in held:
        raise cases.CaseError(403, "the Case Room is started by a payroll person")
    rec = cases.read(db, case_id, tenant, email, held)
    _ours(rec)
    if rec.get("requester") == email:
        raise cases.CaseError(403, "the person a case is about does not start the Case Room on it")
    if rec.get("status") not in cases.ACTIVE:
        raise cases.CaseError(409, f"this case is {rec.get('status')}: the Case Room starts on an open case only")
    switch = mode(doc)
    if switch != "on":
        raise cases.CaseError(409, f"casework is {switch} for this company: the Case Room starts a case only while "
                                   "it is on")
    why = _refusals(facts)
    if why:
        raise cases.CaseError(422, "; ".join(why))
    opened_by = {"email": email, "roles": held, "tenant": tenant}
    barred = ff_case.opener_ok(opened_by, tenant)
    if barred:
        raise cases.CaseError(403, barred)
    summary = str(rec.get("summary") or "").strip()
    file = {"id": case_id, "tenant": tenant, "opened_by": opened_by, "facts": facts,
            "said": [{"by": "employee", "text": summary}] if summary else [], "seats": {SIGN_OFF: []},
            "source": "desk", "opened_at": now.isoformat()}
    fs, ref, case_ref = cases._fs(), db.collection(CASE_FILES).document(case_id), cases._ref(db, case_id)

    @fs.transactional
    def _tx(tx):
        have = ref.get(transaction=tx)
        snap = case_ref.get(transaction=tx)
        now_rec = (snap.to_dict() or {}) if snap.exists else {}
        if now_rec.get("tenant") != tenant or now_rec.get("status") not in cases.ACTIVE:
            raise cases.CaseError(409, "this case has changed since the page was loaded")
        if have.exists:
            first = have.to_dict() or {}
            if first.get("tenant") != tenant or _opener(first) != email or first.get("facts") != facts:
                raise cases.CaseError(409, "the Case Room already carries this case: a correction is a new case")
            return first, "again", not now_rec.get("casework")
        tx.set(ref, file)
        tx.update(case_ref, {"audit_pending": _event(now_rec, "started")})
        return file, "started", True

    got, outcome, send = _tx(db.transaction())
    cases._flush(db, case_id)                        # the event, or one a failed write left behind on the case
    if send:
        publish(tenant, case_id, "open", session)
        _queued(db, case_id, tenant, switch, now)
    _row("start", tenant, case_id, outcome if send else "already_taken_up")
    return got


def sign(db, tenant: str, email: str, held, case_id: str, decision: str, reason: str, acknowledged, doc,
         now: datetime | None = None, session=None) -> dict:
    """A second payroll person's answer at the sign-off (SIGN, above). Returns the answer kept."""
    email, held, now = (email or "").lower(), sorted(set(held or ())), now or datetime.now(timezone.utc)
    rec = cases.read(db, case_id, tenant, email, held)
    _ours(rec)
    if PAYROLL not in held:
        raise cases.CaseError(403, "a sign-off is a payroll person's")
    if rec.get("requester") == email:
        raise cases.CaseError(403, "the person a case is about does not sign its settlement")
    if mode(doc) == "off":
        raise cases.CaseError(409, "casework is off for this company: the Case Room takes no answer while it is off")
    seats = _seats()
    attempt = {"email": email, "tenant": tenant, "roles": held, "decision": decision,
               "reason": str(reason or "").strip(), "acknowledged": list(dict.fromkeys(str(a) for a in acknowledged or ())),
               "answered_at": now.astimezone(cases.IST).isoformat(timespec="seconds")}
    fs, ref, case_ref = cases._fs(), db.collection(CASE_FILES).document(case_id), cases._ref(db, case_id)

    @fs.transactional
    def _tx(tx):
        file = _file(db, case_id, tenant, tx)
        snap = case_ref.get(transaction=tx)
        now_rec = (snap.to_dict() or {}) if snap.exists else {}
        if file is None:
            raise cases.CaseError(409, "the Case Room has not started this case")
        asked, waiting = _waiting(file)
        if asked is None:
            raise cases.CaseError(409, "the case is not waiting for a sign-off")
        if waiting:                                   # an answer the board has not taken yet
            same = {k: waiting[-1].get(k) for k in SAME} == {k: attempt[k] for k in SAME}
            return waiting[-1], "again" if same else "another"
        request = asked.get("request") or {}
        blocking = {str(f.get("id")) for f in request.get("blocking") or () if isinstance(f, dict)}
        stray = [a for a in attempt["acknowledged"] if a not in blocking]
        if stray:
            raise cases.CaseError(422, "not a blocking finding of this sign-off: " + ", ".join(stray))
        why = seats.refuse(SEAT, attempt, {**file, "id": case_id}, request)
        if why:
            raise cases.CaseError(403 if _opener(file) == email else 422, why)
        answers = list((file.get("seats") or {}).get(SIGN_OFF) or [])
        tx.update(ref, {"seats": {**(file.get("seats") or {}), SIGN_OFF: answers + [attempt]}})
        tx.update(case_ref, {"audit_pending": _event(now_rec, "approved" if decision == "approve" else "rejected")})
        return attempt, "signed"

    kept, outcome = _tx(db.transaction())
    cases._flush(db, case_id)                        # the event, or one a failed write left behind on the case
    publish(tenant, case_id, "resume", session)       # again too: a resume that never went out is sent now
    _row("sign", tenant, case_id, outcome, decision if outcome != "another" else None)
    if outcome == "another":
        raise cases.CaseError(409, "another payroll person's answer already waits for the Case Room: it has been "
                                   "sent again")
    return kept
