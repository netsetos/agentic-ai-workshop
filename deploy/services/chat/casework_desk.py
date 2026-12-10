"""The Case Room's human steps in DocuMind's own interface (after Module 10): a payroll person starts the Case Room on a
leaver's exit-dues case from the facts they confirm and what is proposed on it, the person who started it reviews a
plan that departs from the approved template, the person who opened a case gives the facts it waits for, a second
payroll person signs the statement it drafts or sends it back with a reason, and a legal reviewer of the company rules
on each contested point the Bench escalates. The case routes call it (services/chat/desk.py), and the Desk page shows
it (services/frontend/desk.py):

    GET  /v1/cases/{id}/casework          view(): the Case Room's side of one exit-dues case, for the payroll queue's
                                          readers (payroll, people_ops): the switch, who started it, with which facts
                                          and proposals, the facts it waits for, and what the seat it waits at asks -
                                          the plan's departures, or the statement, the findings, each blocking finding
                                          by its id - with its due date
    POST /v1/cases/{id}/casework          start(): a payroll person starts it with the facts they confirm and what is
                                          proposed
    POST /v1/cases/{id}/casework/facts    supply(): the person who opened it gives the facts it waits for
    POST /v1/cases/{id}/casework/review   review(): the person who started it approves the departing plan, or rejects it
    POST /v1/cases/{id}/casework/sign     sign(): a second payroll person approves or rejects the statement
    GET  /v1/casework/rulings             rulings(): the contested points waiting for a ruling, for the company's legal
                                          reviewers (grc_member) alone
    POST /v1/cases/{id}/casework/rule     rule(): a legal reviewer chooses one reading of the point, with a reason

THE PERSON is the one the route verified (the IAP assertion the UI forwards: desk._who()); the opener, the reviewer,
the signer and the legal reviewer are never a field of a request, and their roles are the roster's
(shared/roles.roles_for) when they act. The person a case is about neither starts, reviews, signs nor rules on it.

START. The case is the tenant's exit_dues case in the payroll queue, open, acknowledged or in progress, and not the
Case Room's own hand-over; the person holds payroll; the tenant's casework switch is on (tenant_settings.casework, read
as commands/case_board.casework_mode() reads it). The facts are typed (desk.CaseworkFacts), of their kinds
(shared/ff_case.fact_errors) and complete (ff_case.unconfirmed(): every fact a line needs among them), so a case started
here never stops for a fact the form could have asked. What is proposed goes in beside them (PROPOSALS, below). One
transaction writes the case file and the case's audit event (case.update, by the queue: shared/cases.py writes it to
the bucket); then {tenant, case_id, action: open} is published, and the case's queue record says the Case Room has it
("queued") until the worker's own view replaces it. The case file is casework/{id}, the worker's input
(services/casework/worker.py), in the shape of a case of evals/ff_cases.jsonl:

    {id, tenant, opened_by: {email, roles, tenant}, facts (and facts.proposed), said, seats: {sign_off: []}, source,
     opened_at}

said holds the leaver's own words, the case's summary, as the employee's note, so the Case Room's gate reads them before
any model does (shared/desk_rules.gate): a POSH or grievance disclosure pauses the case for People Ops. One case file a
case: a second press with the same facts and proposals by the same person publishes the open again while the worker has
not taken the case up (a publish that failed is retried that way); any other is 409, because a correction is a new case.

PROPOSALS. What a person proposes on the case is never a fact, and never in the fact sheet: a deduction from the final
wages under one of shared/ff_case.DEDUCTION_HEADS with its amount in whole rupees, a hold until exit clearance, the days
of leave the employee asks to set off against the notice period, an encashment cap a manager stated for the handbook's
LV-07. They go into facts.proposed as the board reads them (ff_case.PROPOSALS), each with who proposed it, which the
form's own words say (PROPOSED_BY): the opener a deduction and a hold, the employee a set-off, a manager a stated cap.
One deduction a head and one of each other kind; a set-off on a resignation only, the one exit with a notice to set
leave off against. The Case Room pays or deducts none of them: the auditor makes each a point for the person who decides
it, or a finding; the Advocate's checks may block the sign-off until the signer acknowledges them; and a deduction or a
hold the Bench escalates goes to the legal reviewer after the wages are handed over, so it never holds them.

SUPPLY. A case the casework worker left waiting for a fact (its queue record's stage needs_fact: one an operator opened
with a fact missing, as a start here never is) goes on once its opener gives what it asks for: ff_case.missing_facts()
of the case file, every one of them and no other. The person is the case file's opener, still holding a role that opens
a case (ff_case.OPENERS), never the person the case is about, while the switch is not off. The facts are held to the
board's own rule, ff_case.facts_supplied(), against the case file as it stands; one transaction adds them to its facts
with the case's audit event, then {tenant, case_id, action: resume} is published, and the worker holds them to the same
rule before the board goes on. The same facts pressed again while the case still waits publish the resume again; other
facts are 409, and the resume for the first is sent again.

THE SEATS. The board waits at one seat at a time, and the casework worker copies what that seat asks into the case
file beside its answers, asks.<the seat's list> (services/casework/worker.py's ask()). An answer is taken while the
board waits there and the switch is not off. It is stamped here (answered_at in India's time, as a seat's due_by is an
Indian date) and checked here by the board's own rule, commands/case_seats.refuse(), against the request the board
asked with. One transaction appends it to the seat's list with the case's audit event, then {tenant, case_id, action:
resume} is published; the board checks the answer again when it resumes. The same answer pressed again, while the board
has not taken it, publishes the resume again; another answer then is 409, and the resume is sent again.

    REVIEW  plan_review: {email, tenant, roles, decision, reason, answered_at}. Only the person who opened the case
            approves the plan that departs from the template, or rejects it with a reason: the template then runs
            unchanged.
    SIGN    sign_off: {email, tenant, roles, decision, reason, acknowledged, answered_at}. A payroll person of the
            case's company, never the person who opened it, approves only with every blocking finding acknowledged by
            its id, and gives a reason with every rejection.
    RULE    legal: {email, tenant, roles, decision: decide, point, reading, reason, answered_at}. A grc_member of the
            case's company chooses one of the point's candidate readings, with a reason, for the point the board asks
            about now: an answer for another point is 409.

THE RULINGS. A legal reviewer does not read the payroll queue (shared/desk_law.QUEUES), and nothing here makes them
one. rulings() lists the company's case files whose board waits at the legal reviewer's seat, each by its case id with
what the seat asks and nothing more - the question, the candidate readings with their basis, the reading more
favourable to the employee, the Bench's votes and evidence, the due date - never the statement, a fact, the opener or
the leaver. A case file is listed, and rule() takes an answer for it, only when its id is the company's exit-dues case
in the payroll queue (the queue record is read here, never returned), and never to the person that case is about.

THE MESSAGE goes to the documind-casework topic over REST (Pub/Sub's topics.publish, as services/gchat/post.py
publishes), as documind-chat-sa, the one account terraform/casework.tf lets publish there. It holds the tenant, the case
and the action, nothing else. A publish that fails is a 503, and what was written stays: the next press sends it.

THE ROWS. One "casework_desk" row a start, a supply or an answer: the tenant, the case, the action (start, supply,
review, sign, rule), the outcome and, for an answer, its decision. Never a fact, a proposal, a figure, a reading, a
reason or a name.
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
# Each seat's list of answers in the case file, and the seat that list answers (commands/case_seats.FIXTURE).
SIGN_OFF, SEAT = "sign_off", "payroll_approver"
PLAN_REVIEW, INITIATOR = "plan_review", "initiator"
LEGAL, RULER = "legal", "legal_reviewer"
PAYROLL = "payroll"                            # who starts a case here and who signs it (case_seats.SEATS)
GRC = "grc_member"                             # who rules on a contested point (case_seats.SEATS)
READERS = desk_law.QUEUES["payroll"]["read"]   # payroll and people_ops: the payroll queue's readers
# What makes a press the same answer again, at each seat.
SAME = {SIGN_OFF: ("email", "decision", "reason", "acknowledged"), PLAN_REVIEW: ("email", "decision", "reason"),
        LEGAL: ("email", "point", "reading", "reason")}
WAITS = {SIGN_OFF: "a sign-off", PLAN_REVIEW: "a plan review", LEGAL: "a ruling"}
NEEDS_FACT = "needs_fact"                      # services/casework/worker.py's stage of a case that waits for a fact
# Who proposed each kind, as the Desk page's form words it (PROPOSALS above), and the clause a stated cap is for
# (shared/ff_case.POINTS: the stated cap is a point on the handbook's LV-07).
PROPOSED_BY = {"deduction": "initiator", "hold_until_clearance": "initiator", "set_off_leave": "employee",
               "stated_cap": "manager"}
STATED = {"clause": ff_case.POINTS["stated_cap"]["handbook"], "arg": "cap"}
COUNTS = {"deduction": "amount", "set_off_leave": "days", "stated_cap": "value"}   # each kind's whole number, if any
# What a seat's request shows: the sign-off's and the plan review's to the payroll queue's readers, a ruling's to the
# legal reviewers. Each with why the board refused the last answer, if it did.
SHOWN = ("asks", "decisions", "due_by", "statement", "findings", "points", "tracks", "advocacy", "blocking")
PLAN_SHOWN = ("asks", "decisions", "due_by", "departures")
RULING_SHOWN = ("asks", "decisions", "due_by", "point", "question", "candidates", "favourable", "votes", "evidence",
                "basis")
RULINGS_MAX = 50                               # the case files one rulings list reads
OFF = "casework is off for this company: the Case Room takes no answer while it is off"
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


def _not_ours(rec: dict) -> str | None:
    """Why the Case Room does not carry this case, or None: it carries an exit-dues case of the payroll queue, and not
    its own hand-over."""
    if rec.get("case_type") != "exit_dues" or rec.get("queue") != "payroll":
        return "the Case Room carries exit-dues cases of the payroll queue only"
    if rec.get("source") == "casework":
        return "this case is the Case Room's own hand-over: it carries the signed settlement"
    return None


def _ours(rec: dict) -> None:
    why = _not_ours(rec)
    if why:
        raise cases.CaseError(409, why)


def _record(db, case_id: str, tenant: str) -> dict | None:
    """The case's queue record when it is this tenant's, read here for a legal reviewer, who does not read the payroll
    queue: never returned to them."""
    if not cases.ID.match(case_id or ""):
        return None
    snap = cases._ref(db, case_id).get()
    rec = (snap.to_dict() or {}) if snap.exists else None
    return rec if rec and rec.get("tenant") == tenant else None


def _file(db, case_id: str, tenant: str, tx=None) -> dict | None:
    """The case's case file, when it is this tenant's."""
    snap = db.collection(CASE_FILES).document(case_id).get(transaction=tx)
    doc = (snap.to_dict() or {}) if snap.exists else None
    return doc if doc is not None and doc.get("tenant") == tenant else None


def _opener(file: dict | None) -> str:
    return str(((file or {}).get("opened_by") or {}).get("email") or "").lower()


def _waiting(file: dict | None, name: str = SIGN_OFF) -> tuple[dict | None, list]:
    """(what the seat whose list is `name` asks, or None when the board does not wait there; the answers it has not
    taken yet)."""
    asked = ((file or {}).get("asks") or {}).get(name)
    if not isinstance(asked, dict):
        return None, []
    answers = list(((file or {}).get("seats") or {}).get(name) or [])
    return asked, answers[int(asked.get("used") or 0):]


def _shown(asked: dict | None, keys) -> dict | None:
    """A seat's request as its reader sees it: the fields `keys` names, and why the board refused the last answer."""
    if asked is None:
        return None
    request = asked.get("request") or {}
    return {**{k: request.get(k) for k in keys}, "refused": asked.get("refused")}


def facts_kept(given: dict) -> dict:
    """Facts as the case file keeps them (shared/ff_case.FACTS' kinds): a date as YYYY-MM-DD, the state as the holiday
    calendar spells it, and nothing for a fact not given."""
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
    return out


def proposals_of(given) -> list[dict]:
    """What is proposed, as facts.proposed keeps it (PROPOSALS, above): each kind with its own fields alone - a
    deduction's head and amount, a set-off's days, a stated cap's days for its clause - and who proposed it."""
    out = []
    for p in given or ():
        kind = (p or {}).get("kind")
        item = {"kind": kind, **({"head": p.get("head")} if kind == "deduction" else {}),
                **({COUNTS[kind]: p.get(COUNTS[kind])} if kind in COUNTS else {}),
                **(STATED if kind == "stated_cap" else {})}
        out.append({**item, "by": PROPOSED_BY.get(kind)})
    return out


def facts_of(given: dict, proposed=()) -> dict:
    """The facts a payroll person confirms and what they record as proposed, as the case file keeps them: facts_kept(),
    with proposals_of() in facts.proposed."""
    return {**facts_kept(given), "proposed": proposals_of(proposed)}


def _proposal_refusals(facts: dict) -> list[str]:
    """Why what is proposed cannot go into the case file (PROPOSALS, above): a whole number not above 0, who proposed it
    not the form's, a head proposed twice or another kind more than once, or a set-off with no resignation."""
    why, proposed = [], [p for p in facts.get("proposed") or () if isinstance(p, dict)]
    for p in proposed:
        kind, count = p.get("kind"), COUNTS.get(p.get("kind"))
        n = p.get(count) if count else None
        if count and (isinstance(n, bool) or not isinstance(n, int) or n < 1):
            why.append(f"a {kind}'s {count} is a whole number above 0")
        if kind in PROPOSED_BY and p.get("by") != PROPOSED_BY[kind]:
            why.append(f"a {kind} is recorded as the {PROPOSED_BY[kind]}'s")
    heads = [p.get("head") for p in ff_case.deductions(facts)]
    why += [f"one deduction a head: {h} is proposed twice" for h in sorted({h for h in heads if heads.count(h) > 1})]
    kinds = [p.get("kind") for p in proposed if p.get("kind") != "deduction"]
    why += [f"{k} is proposed once at most" for k in sorted({k for k in kinds if kinds.count(k) > 1})]
    if "set_off_leave" in kinds and facts.get("event") != "resignation":
        why.append("set_off_leave is a resignation's only: leave is set off against a notice period")
    return why


def _refusals(facts: dict) -> list[str]:
    """Why these facts cannot start a case: not of their kinds, a fact the case needs missing, one given that the case's
    kind does not take (an acknowledgement's date on no resignation, a term's expiry on no fixed term), or a proposal
    the case file cannot keep (_proposal_refusals())."""
    why = ff_case.fact_errors(facts)
    why += [f"{k} is needed" for k in ff_case.unconfirmed(facts)]
    if facts.get("ack_date") is not None and facts.get("event") != "resignation":
        why.append("ack_date is a resignation's only")
    if facts.get("term_expired") is not None and facts.get("fixed_term") is not True:
        why.append("term_expired is a fixed term's only")
    return why + _proposal_refusals(facts)


def _event(rec: dict, done: str, by: str = "queue") -> list[dict]:
    """The case's audit_pending with its case.update for a Case Room step (shared/cases.py: the actor is the case's
    reference, never an email). by: the queue, or the seat that answered when it is not the queue's."""
    return cases._pending(rec, "case.update", {"status": rec.get("status"), "by": by, "casework": done})


def _stamp(now: datetime) -> str:
    """An answer's answered_at: India's time, as a seat's due_by is an Indian date."""
    return now.astimezone(cases.IST).isoformat(timespec="seconds")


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


def publish(tenant: str, case_id: str, action: str, session=None, step: str | None = None) -> str:
    """One case message, {tenant, case_id, action}, to the casework topic: its message id. A publish that does not go
    through is a 503, which the next press retries; its row names the step that sent it (start, supply, or the
    answer)."""
    project = os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    data = base64.b64encode(json.dumps({"tenant": tenant, "case_id": case_id, "action": action},
                                       separators=(",", ":")).encode("utf-8")).decode("ascii")
    try:
        resp = (session or _session()).post(f"{PUBSUB_API}/projects/{project}/topics/{TOPIC}:publish",
                                            json={"messages": [{"data": data}]}, timeout=PUBLISH_TIMEOUT_S)
    except Exception:  # noqa: BLE001 - not sent: the case file or the answer stays, and the next press sends it
        resp = None
    if resp is None or not 200 <= resp.status_code < 300:
        _row(step or action, tenant, case_id, "publish_failed")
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


# ---------------------------------------------------------------- an answer at a seat
def _answer(db, tenant: str, case_id: str, name: str, attempt: dict, check, done: str,
            by: str = "queue") -> tuple[dict, str]:
    """One person's answer at the seat whose list is `name` (THE SEATS), in one transaction: the case file read, the
    answer checked against the seat's request (check(file, request) raises the refusal), then appended to the seat's
    list with the case's audit event. (the answer, "kept"); or, while an answer the board has not taken waits, (that
    answer, "again") when this one is the same and (that answer, "another") when it is not."""
    fs, ref, case_ref = cases._fs(), db.collection(CASE_FILES).document(case_id), cases._ref(db, case_id)

    @fs.transactional
    def _tx(tx):
        file = _file(db, case_id, tenant, tx)
        snap = case_ref.get(transaction=tx)
        now_rec = (snap.to_dict() or {}) if snap.exists else {}
        if file is None:
            raise cases.CaseError(409, "the Case Room has not started this case")
        asked, waiting = _waiting(file, name)
        if asked is None:
            raise cases.CaseError(409, f"the case is not waiting for {WAITS[name]}")
        check({**file, "id": case_id}, asked.get("request") or {})
        if waiting:                                   # an answer the board has not taken yet
            same = {k: waiting[-1].get(k) for k in SAME[name]} == {k: attempt.get(k) for k in SAME[name]}
            return waiting[-1], "again" if same else "another"
        answers = list((file.get("seats") or {}).get(name) or [])
        tx.update(ref, {"seats": {**(file.get("seats") or {}), name: answers + [attempt]}})
        tx.update(case_ref, {"audit_pending": _event(now_rec, done, by)})
        return attempt, "kept"

    return _tx(db.transaction())


def _sent(db, tenant: str, case_id: str, step: str, kept: dict, outcome: str, decision: str, session,
          another: str) -> dict:
    """After an answer's transaction: the case's audit event written, the resume published (again too: a resume that
    never went out is sent now), the row, and 409 when another answer already waits."""
    cases._flush(db, case_id)                        # the event, or one a failed write left behind on the case
    publish(tenant, case_id, "resume", session, step)
    done = {"review": "reviewed", "sign": "signed", "rule": "ruled"}[step]
    _row(step, tenant, case_id, done if outcome == "kept" else outcome, decision if outcome != "another" else None)
    if outcome == "another":
        raise cases.CaseError(409, another)
    return kept


def _fact_waits(rec: dict, file: dict | None) -> list[str] | None:
    """The facts a case waits for (SUPPLY, above): ff_case.missing_facts() of its case file while the worker left it at
    needs_fact ([] once they are given, until the worker takes them up), or None when it does not wait for a fact."""
    if file is None or (rec.get("casework") or {}).get("stage") != NEEDS_FACT:
        return None
    return ff_case.missing_facts(file.get("facts") or {})


def _opens(email: str, held, tenant: str, file: dict | None) -> bool:
    """The person is the case file's opener and still holds a role that opens a case (ff_case.opener_ok)."""
    who = {"email": email, "roles": sorted(set(held or ())), "tenant": tenant}
    return bool(_opener(file)) and _opener(file) == email and ff_case.opener_ok(who, tenant) is None


# ---------------------------------------------------------------- the routes
def view(db, tenant: str, email: str, held, case_id: str, doc) -> dict:
    """The Case Room's side of one case for the payroll queue's readers: the switch, who started it, the facts they
    confirmed and what they proposed, the facts it waits for, and the request of the seat it waits at - the plan
    review's or the sign-off's - with what this reader may do."""
    email, held = (email or "").lower(), set(held or ())
    rec = cases.read(db, case_id, tenant, email, held)           # 404 unless the reader may read the case
    if not held & set(READERS):
        raise cases.CaseError(403, "the Case Room's side of a case is the payroll queue's")
    _ours(rec)
    switch, file = mode(doc), _file(db, case_id, tenant)
    asked, waiting = _waiting(file)
    plan, planned = _waiting(file, PLAN_REVIEW)
    opener = _opener(file)
    leaver = rec.get("requester") == email
    facts, needs = (file or {}).get("facts") or {}, _fact_waits(rec, file)
    return {"case_id": case_id, "email": email, "tenant": tenant, "switch": switch, "started": file is not None,
            "opened_by": opener or None, "opened_by_you": bool(opener) and opener == email,
            "facts": {k: v for k, v in facts.items() if k != "proposed"} if file else None,
            "proposed": list(facts.get("proposed") or []) if file else None,
            "can_start": (file is None and PAYROLL in held and switch == "on" and not leaver
                          and rec.get("status") in cases.ACTIVE),
            "asked": needs or [],
            "can_supply": bool(needs) and _opens(email, held, tenant, file) and not leaver and switch != "off",
            "seat": _shown(asked, SHOWN), "plan": _shown(plan, PLAN_SHOWN),
            "pending": bool(waiting or planned) or needs == [],
            "can_sign": (asked is not None and PAYROLL in held and bool(opener) and opener != email and not leaver
                         and not waiting and switch != "off"),
            "can_review": (plan is not None and bool(opener) and opener == email and not leaver and not planned
                           and switch != "off")}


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
        publish(tenant, case_id, "open", session, "start")
        _queued(db, case_id, tenant, switch, now)
    _row("start", tenant, case_id, outcome if send else "already_taken_up")
    return got


def supply(db, tenant: str, email: str, held, case_id: str, given: dict, doc, now: datetime | None = None,
           session=None) -> dict:
    """The facts a case waits for, given by the person who opened it (SUPPLY, above): facts_kept() facts, those it asks
    for and no other. Returns the case file's facts."""
    email, held, now = (email or "").lower(), sorted(set(held or ())), now or datetime.now(timezone.utc)
    rec = cases.read(db, case_id, tenant, email, held)
    _ours(rec)
    if not set(held) & set(READERS):
        raise cases.CaseError(403, "the Case Room's side of a case is the payroll queue's")
    if rec.get("requester") == email:
        raise cases.CaseError(403, "the person a case is about does not give its facts")
    if mode(doc) == "off":
        raise cases.CaseError(409, "casework is off for this company: the Case Room takes no fact while it is off")
    given = {k: v for k, v in (given or {}).items() if v is not None}
    fs, ref, case_ref = cases._fs(), db.collection(CASE_FILES).document(case_id), cases._ref(db, case_id)

    @fs.transactional
    def _tx(tx):
        file = _file(db, case_id, tenant, tx)
        snap = case_ref.get(transaction=tx)
        now_rec = (snap.to_dict() or {}) if snap.exists else {}
        if file is None:
            raise cases.CaseError(409, "the Case Room has not started this case")
        needs = _fact_waits(now_rec, file)
        if needs is None:
            raise cases.CaseError(409, "the case is not waiting for a fact")
        if not _opens(email, held, tenant, file):
            raise cases.CaseError(403, "the facts a case waits for are given by the person who opened it")
        facts = file.get("facts") or {}
        if not needs:                                 # given already: the Case Room has not taken them up yet
            same = bool(given) and all(facts.get(k) == v for k, v in given.items())
            return facts, "again" if same else "another"
        if sorted(given) != needs:
            raise cases.CaseError(422, f"the Case Room asks for {', '.join(needs)}, and no other fact")
        after = {**facts, **given}
        _, why = ff_case.facts_supplied(file, {**file, "facts": after})
        if why:
            raise cases.CaseError(422, why)
        tx.update(ref, {"facts": after})
        tx.update(case_ref, {"audit_pending": _event(now_rec, "supplied")})
        return after, "supplied"

    got, outcome = _tx(db.transaction())
    cases._flush(db, case_id)                        # the event, or one a failed write left behind on the case
    publish(tenant, case_id, "resume", session, step="supply")   # again too: a resume that never went out is sent now
    _row("supply", tenant, case_id, outcome)
    if outcome == "another":
        raise cases.CaseError(409, "the facts this case waited for were given already, and they have been sent again: "
                                   "a correction is a new case")
    return got


def review(db, tenant: str, email: str, held, case_id: str, decision: str, reason: str, doc,
           now: datetime | None = None, session=None) -> dict:
    """The answer of the person who opened the case to a plan that departs from the template (THE SEATS: REVIEW).
    Returns the answer kept."""
    email, held, now = (email or "").lower(), sorted(set(held or ())), now or datetime.now(timezone.utc)
    rec = cases.read(db, case_id, tenant, email, held)
    _ours(rec)
    if rec.get("requester") == email:
        raise cases.CaseError(403, "the person a case is about does not review its plan")
    if mode(doc) == "off":
        raise cases.CaseError(409, OFF)
    seats = _seats()
    attempt = {"email": email, "tenant": tenant, "roles": held, "decision": decision,
               "reason": str(reason or "").strip(), "answered_at": _stamp(now)}

    def check(file: dict, request: dict) -> None:
        why = seats.refuse(INITIATOR, attempt, file, request)
        if why:
            raise cases.CaseError(403 if _opener(file) != email else 422, why)

    kept, outcome = _answer(db, tenant, case_id, PLAN_REVIEW, attempt, check,
                            "plan_approved" if decision == "approve" else "plan_rejected")
    return _sent(db, tenant, case_id, "review", kept, outcome, decision, session,
                 "another answer to this plan already waits for the Case Room: it has been sent again")


def sign(db, tenant: str, email: str, held, case_id: str, decision: str, reason: str, acknowledged, doc,
         now: datetime | None = None, session=None) -> dict:
    """A second payroll person's answer at the sign-off (THE SEATS: SIGN). Returns the answer kept."""
    email, held, now = (email or "").lower(), sorted(set(held or ())), now or datetime.now(timezone.utc)
    rec = cases.read(db, case_id, tenant, email, held)
    _ours(rec)
    if PAYROLL not in held:
        raise cases.CaseError(403, "a sign-off is a payroll person's")
    if rec.get("requester") == email:
        raise cases.CaseError(403, "the person a case is about does not sign its settlement")
    if mode(doc) == "off":
        raise cases.CaseError(409, OFF)
    seats = _seats()
    attempt = {"email": email, "tenant": tenant, "roles": held, "decision": decision,
               "reason": str(reason or "").strip(), "acknowledged": list(dict.fromkeys(str(a) for a in acknowledged or ())),
               "answered_at": _stamp(now)}

    def check(file: dict, request: dict) -> None:
        blocking = {str(f.get("id")) for f in request.get("blocking") or () if isinstance(f, dict)}
        stray = [a for a in attempt["acknowledged"] if a not in blocking]
        if stray:
            raise cases.CaseError(422, "not a blocking finding of this sign-off: " + ", ".join(stray))
        why = seats.refuse(SEAT, attempt, file, request)
        if why:
            raise cases.CaseError(403 if _opener(file) == email else 422, why)

    kept, outcome = _answer(db, tenant, case_id, SIGN_OFF, attempt, check,
                            "approved" if decision == "approve" else "rejected")
    return _sent(db, tenant, case_id, "sign", kept, outcome, decision, session,
                 "another payroll person's answer already waits for the Case Room: it has been sent again")


def rulings(db, tenant: str, email: str, held, doc) -> dict:
    """The contested points waiting for a ruling in the reader's company, for its legal reviewers (THE RULINGS): each
    by its case id, with what the legal reviewer's seat asks and what this reader may do, the earliest due first."""
    email, held = (email or "").lower(), set(held or ())
    if GRC not in held:
        raise cases.CaseError(403, "the Case Room's rulings are its legal reviewers', the company's grc_members")
    switch, out = mode(doc), []
    files = list(db.collection(CASE_FILES).where("tenant", "==", tenant).where(f"asks.{LEGAL}.seat", "==", RULER)
                 .limit(RULINGS_MAX).stream())
    for snap in files:
        file = snap.to_dict() or {}
        rec = _record(db, snap.id, tenant)
        asked, waiting = _waiting(file, LEGAL)
        if (file.get("tenant") != tenant or rec is None or _not_ours(rec) or rec.get("requester") == email
                or asked is None):
            continue
        out.append({"case_id": snap.id, **_shown(asked, RULING_SHOWN), "pending": bool(waiting),
                    "can_rule": not waiting and switch != "off"})
    out.sort(key=lambda r: (not r.get("due_by"), str(r.get("due_by") or ""), r["case_id"]))
    return {"email": email, "tenant": tenant, "switch": switch, "rulings": out, "more": len(files) >= RULINGS_MAX}


def rule(db, tenant: str, email: str, held, case_id: str, point: str, reading: str, reason: str, doc,
         now: datetime | None = None, session=None) -> dict:
    """A legal reviewer's ruling on the contested point the board asks about now (THE SEATS: RULE). Returns the answer
    kept."""
    email, held, now = (email or "").lower(), sorted(set(held or ())), now or datetime.now(timezone.utc)
    if GRC not in held:
        raise cases.CaseError(403, "a legal decision is a grc_member's")
    rec = _record(db, case_id, tenant)
    if rec is None or _not_ours(rec):              # a legal reviewer reads no other case: none of its kind is told
        raise cases.CaseError(404, "no such case")
    if rec.get("requester") == email:
        raise cases.CaseError(403, "the person a case is about does not rule on it")
    if mode(doc) == "off":
        raise cases.CaseError(409, OFF)
    seats = _seats()
    attempt = {"email": email, "tenant": tenant, "roles": held, "decision": "decide", "point": str(point or ""),
               "reading": str(reading or ""), "reason": str(reason or "").strip(), "answered_at": _stamp(now)}

    def check(file: dict, request: dict) -> None:
        if request.get("point") != attempt["point"]:
            raise cases.CaseError(409, "the point waiting for a ruling has changed since the page was loaded")
        why = seats.refuse(RULER, attempt, file, request)
        if why:
            raise cases.CaseError(422, why)

    kept, outcome = _answer(db, tenant, case_id, LEGAL, attempt, check, "ruled", by=RULER)
    return _sent(db, tenant, case_id, "rule", kept, outcome, "decide", session,
                 "another legal reviewer's ruling already waits for the Case Room: it has been sent again")
