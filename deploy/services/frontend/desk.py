"""The Desk page, its case half (workshop lesson 5.6): a person is one press away.

    What it reads   GET /v1/cases/offer: the person as the chat service saw them, their roles, the Desk's switches as
                    the doors read them (desk_gate, desk_route), the kinds of case set up in their company, and the
                    POSH card (each office's Internal Committee members and its Local Committee contact).
                    GET /v1/cases: the cases they raised and, for a queue role, their inbox. Both answers name the
                    email and the company the service saw, and the page draws no case data unless they are the
                    signed-in person's: a UI running without IAP calls as its own account.
    Tell the Desk   Only for an employee (a leaver has the case desk alone, shared/roles.py), and only while desk_gate
                    is not off, because with it off the door lets every turn through to a model. The words go to POST
                    /v1/chat, through the chat door in front of it (services/chat/desk.py). A gate hit gets the door's
                    fixed reply - no model call, or with desk_gate on, the one check that found it - and the case it
                    offers (case_offer): the POSH card opens at once; another kind gets a button that starts it. Other
                    words get the chat service's direct answer, shown as the Chat page shows it. What was typed goes to
                    /v1/chat and nowhere else: never shown back, never kept (the form clears on Send), never in a case.
    Raise a case    Always shown, with the kinds the offer lists. POSH opens at once from its card and holds no text:
                    one token per office and choice of members, a "Recorded" panel for the office it was recorded for,
                    and "Record another" to start again. When the service cannot open it (409: none of the chosen
                    members can receive a case yet; 503: their roles could not be read), its words are shown under
                    the contacts. The other kinds come back as a draft the person edits, then sends with a token of
                    the page's own (the same press twice is one case) or cancels, which deletes it. A draft not sent
                    within 30 minutes expires: the person's words and kind come back in the form.
    Your cases      The cases this person raised and sent.
    Your inbox      Only for a person with a queue role, and only the cases of the queues those roles read, open ones
                    first. The page holds the service's list to the same rule (QUEUES, a copy of
                    shared/desk_law.QUEUES), so it never shows another queue's case or who raised it.

When the roles cannot be read (GET /v1/cases fails, or roles_for's "unread"), the page shows Raise a case and nothing
else: shared/roles.py allows only the case desk then. The routed Desk's answers (workshop lesson 10.4) are
routed_half(), which desk_page() reaches only for an employee while desk_route is on or single; with desk_route off or
shadow, the page is the case half alone.

A case the Case Room carries (after Module 10) shows, under Your cases and in the inbox, where the casework worker
has it: its stage, how far it has come in counts, why it stopped, and the payroll case it was handed over as
(shared/cases.py's "casework" view). The payroll case it hands over shows the signed settlement: who signed it, what is
paid now and what waits for a ruling, its clocks and the statement. Both come from the service, shown as text.

The Case Room's human steps (services/chat/casework_desk.py) are in the payroll inbox, on a leaver's exit-dues case,
and in a list of their own for a legal reviewer. While the company's casework switch is on (GET /v1/cases names it to
the payroll queue's readers), a payroll person who is not the leaver gets Start the Case Room: every fact the Case Room
works from, asked in plain words, with the last working day the leaver gave filled in, and what is proposed on the case
- up to three deductions, a hold until exit clearance, the leave the employee asks to set off, an encashment cap a
manager stated - each worded with who proposes it, sent to POST /v1/cases/{id}/casework. Who starts it, gives a fact,
reviews, signs or rules is the signed-in person, never a field. While the Case Room waits for a fact (a case an operator
opened without one), the payroll queue's readers see which it asks for, and the person who opened the case gets a form
asking each, sent to POST /v1/cases/{id}/casework/facts. While the Case Room waits at a seat, the payroll queue's
readers see what it asks (GET /v1/cases/{id}/casework). At the plan review, the steps its plan adds to the approved
template: the person who started the case approves the plan, or sends it back with a reason and the template runs
unchanged (POST /v1/cases/{id}/casework/review). At the sign-off, the facts confirmed, what was proposed, the
statement, its findings and each blocking finding: a payroll person who did not start the case ticks each blocking
finding, and Approve stays disabled until every one is ticked, or sends the statement back with a reason (POST
/v1/cases/{id}/casework/sign). The person who started it is told a second person signs; People Ops reads it and does
not sign; the leaver sees the progress lines alone. A legal reviewer (grc_member) does not read the payroll queue:
Rulings the Case Room asks for lists the company's contested points waiting for a ruling (GET /v1/casework/rulings),
each with its question, the readings with their basis, the Bench's votes and evidence and the due date, and nothing of
the case but its reference. They choose one reading and give their reason (POST /v1/cases/{id}/casework/rule).

Every call goes to the chat service with chat.py's _headers(CHAT_URL): the UI's own ID token for Cloud Run, and the
person's IAP assertion forwarded, so the service decides who is asking and for which company, never this page. The page
holds none of shared/desk_law.py's wording: the fixed replies, the clocks and the law a case rests on are shown as the
service sends them. A call that does not work is told in a plain sentence of the page's own, by its status; only the
POSH card's 409 and 503, written for the person, are shown in the service's words. No call can show a traceback.

routed_half(): while desk_route is on or single, an employee gets Ask the Desk in place of Tell the Desk: the question
goes to POST /v1/desk with the page's Desk session (and the draft it shows, if any), and the reply comes back as the
desks answered it - each desk's section through the Chat page's renderer with its citations, the statute desk's
in-force lines inside its text, a clarify's two buttons, the chips a reply offers (ask another desk, or raise a case),
the out_of_scope reply and the case it points to: the POSH card opens at once, and a drafted case waits under Raise a
case to be checked and sent. The reply is shown only when it names the signed-in person and their company; the question
is never shown back or kept, and a 409 (a chip no longer on offer) has its own plain sentence.
"""
from __future__ import annotations

import html
import re
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone

import requests
import streamlit as st

from auth import tenant_for
from chat import CHAT_URL, _as_source, _headers
from citations import render_with_citations

CASE_TIMEOUT_S = 30
CHAT_TIMEOUT_S = 120           # chat.py's: above the chat service's own bound on a turn
QUESTION_MAX = 4000            # ChatRequest.question's max_length (services/chat/agent.py)
SUMMARY_MAX = 1000             # shared/cases.SUMMARY_MAX: the longest summary the case routes take
IST = timezone(timedelta(hours=5, minutes=30))
CASE_ID = re.compile(r"^[0-9a-f]{32}$")
LAW_URL = re.compile(r"^https://[^\s()<>\[\]]+$")    # a law link, with nothing that could break out of it

# The six kinds of case the button offers (shared/desk_law.CASE_TYPES), in plain words: as the person chooses one, and
# as a list names it.
CASE_TYPES = {
    "posh": "Sexual harassment at work (POSH)",
    "grievance": "A complaint about how I am treated at work",
    "privacy_request": "My personal data: see it, correct it or delete it",
    "exit_dues": "Money owed to me after leaving: salary, leave or gratuity",
    "people_query": "A question for the HR team",
    "human_requested": "I want to talk to a person",
}
CASE_NAMES = {"posh": "POSH complaint", "grievance": "Grievance", "privacy_request": "Personal data request",
              "exit_dues": "Dues after leaving", "people_query": "Question for HR",
              "human_requested": "Asked for a person"}
# The button under a fixed reply that starts the case it offers (POSH needs none: its card opens at once).
START = {"grievance": "Raise a grievance", "privacy_request": "Make a personal data request",
         "exit_dues": "Ask about money owed after leaving", "people_query": "Ask the HR team",
         "human_requested": "Ask for a person"}
STATUS = {"draft": "Not sent yet", "open": "Sent", "acknowledged": "Seen by the team", "in_progress": "Being worked on",
          "resolved": "Resolved", "closed": "Closed", "withdrawn": "Withdrawn"}
# services/casework/worker.STAGES: where the Case Room has a case, in plain words.
CASEWORK_STAGES = {
    "queued": "Waiting to start", "working": "Being worked out",
    "awaiting_sign_off": "Waiting for a second payroll person to sign",
    "awaiting_plan_review": "Waiting for the person who opened it to review the Case Room's plan",
    "awaiting_ruling": "Handed over to payroll; a contested point waits for a legal ruling", "drained": "Paused",
    "switched_off": "Paused: casework is off for this company",
    "shadow": "Worked out in shadow mode: nothing was handed over",
    "failed": "Could not be worked out: People Ops is told",
    "ended": "Ended", "handed_over": "Handed over to payroll", "rejected": "Sent back at the sign-off",
    "withdrawn": "Withdrawn: the resignation was withdrawn", "stopped": "Stopped: a person looks at it",
    "needs_fact": "Waiting for a fact from the person who opened it",
    "unachievable": "Cannot be worked out from the company's documents: People Ops is told",
    "paused_gate": "Paused for People Ops", "refused": "Refused at the front door"}
MOVE = {"acknowledged": "Acknowledged (we have seen it)", "in_progress": "In progress", "resolved": "Resolved",
        "closed": "Closed"}
ACTIVE = ("open", "acknowledged", "in_progress")           # shared/cases.ACTIVE: a case still being worked on
# The Case Room's start (services/chat/casework_desk.py): what ended the employment (shared/ff_case.EVENTS), the states
# whose holidays the kit counts (shared/ff_calendar.STATES), and each fact a payroll person confirms, in plain words
# (shared/ff_case.FACTS: CONFIRMED, then ack_date and term_expired, which a case's kind asks for).
EXIT_EVENTS = {"resignation": "Resignation", "removal": "Removal from service", "dismissal": "Dismissal from service",
               "retrenchment": "Retrenchment", "expiry": "The end of a fixed term"}
STATES = ("Karnataka", "Maharashtra", "Tamil Nadu", "Delhi", "Gujarat", "Uttar Pradesh")
FACTS = {"event": "What ended the employment", "last_working_day": "Last working day",
         "ack_date": "The day the resignation was acknowledged in writing (a resignation only)",
         "grade": "Grade, as the handbook names it (for example E3)", "state": "State the employee works in",
         "monthly_wage": "Monthly wage last drawn, in whole rupees",
         "service_years": "Completed years of continuous service",
         "service_months": "Months of service beyond those years (0 to 11)",
         "leave_balance": "Earned leave balance on the last working day, in days",
         "confirmed": "Confirmed in the job (past probation)?",
         "on_probation": "Still on probation on the last working day?",
         "managerial": "Employed mainly in a managerial or administrative role?",
         "fixed_term": "Employed on a fixed term?", "term_expired": "Has the fixed term expired? (a fixed term only)"}
FLAGS = ("confirmed", "on_probation", "managerial", "fixed_term", "term_expired")
YES_NO = ("Yes", "No")
TOPS = {"monthly_wage": 100_000_000, "service_years": 60, "service_months": 11, "leave_balance": 1000}
KEYS = {"last_working_day": "lwd", "ack_date": "ack"}       # the start form's widget keys, where not the fact's name
# What may be proposed on a case (shared/ff_case.PROPOSALS): the heads a deduction is for (ff_case.DEDUCTION_HEADS), in
# plain words, and how many the form offers. The form's words say who proposes each kind, as the case file records it.
DEDUCTION_HEADS = {"notice_pay": "Pay for the notice not served", "damage": "Damage to or loss of goods in their care",
                   "advance": "An advance paid to them", "joining_bonus": "A joining bonus",
                   "training_bond": "A training bond"}
DEDUCTION_ROWS = 3
PROPOSE = {"hold": "Hold the settlement until exit clearance is done (you propose it)",
           "set_off": "Leave the employee asks to set off against the notice period, in days (a resignation only)",
           "cap": "An encashment cap their manager stated, in days"}
PROPOSED = {"deduction": "A deduction proposed by the person who started the case",
            "hold_until_clearance": "A hold until exit clearance, proposed by the person who started the case",
            "set_off_leave": "Leave the employee asks to set off against the notice",
            "stated_cap": "An encashment cap a manager stated"}
PAYROLL = "payroll"                                          # who starts the Case Room on a case, and who signs
GRC = "grc_member"                                           # who rules on a contested point (commands/case_seats.py)
# shared/cases.NEXT: the moves a queue may make from each status.
NEXT = {"open": ("acknowledged", "in_progress", "resolved", "closed"),
        "acknowledged": ("in_progress", "resolved", "closed"),
        "in_progress": ("resolved", "closed"),
        "resolved": ("in_progress", "closed")}
# shared/desk_law.QUEUES: the roles that read a queue's cases ("read"), move them along ("status"), and read one only
# when the person who raised it chose to share it ("opt_in"). ic:<unit> is a POSH queue: only the Internal Committee
# members of that unit (ic_member:<unit>) whom the person chose.
QUEUES = {
    "grc": {"read": ("grc_member",), "status": ("grc_member",), "opt_in": ("people_ops",)},
    "privacy": {"read": ("privacy",), "status": ("privacy",), "opt_in": ()},
    "payroll": {"read": ("payroll", "people_ops"), "status": ("payroll",), "opt_in": ()},
    "people": {"read": ("people_ops",), "status": ("people_ops",), "opt_in": ()},
}
IC_QUEUE, IC_ROLE = "ic:", "ic_member:"
EMPLOYEE = "employee"          # shared/roles.EMPLOYEE: the one role with the answer desks, so the one with the box
UNREAD = "unread"              # shared/roles.UNREAD: what a failed role read gives
ROUTED_MODES = ("on", "single")
# The buttons under a routed reply (services/chat/desk_routes.DESKS' chip labels): ask another desk, or a person.
ROUTED_CHIPS = {"handbook": "Ask what the company handbook says", "statute": "Ask what the law says",
                "case": "Raise a case"}

SIGN_IN = ("The case desk needs your company's sign-in (IAP), and it could not confirm that you are the person signed "
           "in here, so nothing is shown. Please ask your administrator to check the sign-in.")
POSH_KEEPS = ("The record keeps your name, your office and the members you chose, and none of your words. Only those "
              "members see it in their inbox.")
# What the person is told when a call does not work: the sentence for that place first, then the one for the status.
# Never the service's own words, which are written for an engineer and can repeat what was sent.
PLAIN = {
    0: "The Desk could not be reached just now. Please try again in a minute.",
    401: "The Desk could not confirm who you are. Please reload the page, or sign in again.",
    403: "Your account cannot do this here. If you think it should, please ask the People team.",
    404: "This case could not be found. It may have been withdrawn.",
    409: "This case has changed since the page was loaded. Please reload the page.",
    413: "That is too long. Please shorten it and try again.",
    422: "Please check what you entered and try again.",
    501: "Cases are not available in this version of DocuMind. Please contact the People team directly.",
    503: "The Desk is not available just now. Please try again in a minute.",
}
IN_PLACE = {
    ("offer", 403): "Your account cannot raise a case here. If you think it should, please ask the People team.",
    ("draft", 409): "Your company has not set up this kind of case here yet. Please contact the People team directly.",
    ("send", 409): "This request was already sent or cancelled. Look for it under Your cases.",
    ("cancel", 409): "This case is closed, so it cannot be withdrawn.",
    ("move", 403): "Only the team this case was sent to can change its status.",
    ("move", 409): "This case cannot move to that status now. Please reload the page to see where it is.",
    ("casework_start", 403): "Only a payroll person who is not the leaver starts the Case Room on a case.",
    ("casework_start", 409): "The Case Room already has this case, or it is not switched on for your company. Please "
                             "reload the page.",
    ("casework_start", 422): "Please check the facts you entered and try again.",
    ("supply", 403): "Only the person who opened this case gives the facts it asks for.",
    ("supply", 409): "This case no longer waits for these facts, or they were given already. Please reload the page.",
    ("supply", 422): "Please check the facts you entered and try again.",
    ("sign", 403): "You cannot sign this settlement: a second payroll person, who did not start the case, signs it.",
    ("sign", 409): "This sign-off has changed since the page was loaded. Please reload the page.",
    ("sign", 422): "To approve, acknowledge every blocking finding; to send it back, give your reason.",
    ("review", 403): "Only the person who started this case reviews the Case Room's plan.",
    ("review", 409): "This plan review has changed since the page was loaded. Please reload the page.",
    ("review", 422): "To send the plan back, give your reason.",
    ("rule", 403): "You cannot rule on this point: a legal reviewer of your company rules, never on a case about "
                   "themselves.",
    ("rule", 404): "This point could not be found any more. Please reload the page.",
    ("rule", 409): "This point has changed since the page was loaded, or a ruling on it already waits. Please reload "
                   "the page.",
    ("rule", 422): "Choose one of the readings and give your reason.",
}
ASK_PROBLEM = {409: "That choice is no longer on offer. Please ask your question again."}
GONE = {404: "This request was not sent: it could not be found any more.",
        410: "This request was not sent: a request is kept for 30 minutes only."}


# ---------------------------------------------------------------- the calls
def _api(method: str, path: str, body: dict | None = None, timeout: int = CASE_TIMEOUT_S):
    """(status, JSON body or None) from the chat service, as the person. A call that does not arrive is (0, None)."""
    try:
        r = requests.request(method, f"{CHAT_URL}{path}", json=body, headers=_headers(CHAT_URL), timeout=timeout)
    except Exception:  # noqa: BLE001 - the page says the Desk could not be reached; it never shows a traceback
        return 0, None
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, None


def _problem(status: int, place: str = "") -> str:
    return (IN_PLACE.get((place, status)) or PLAIN.get(status)
            or f"The Desk could not do this just now (error {status}). Please try again in a minute.")


def _posh_problem(status: int, body) -> str:
    """The POSH card's 409 (whom to contact instead) and 503 (try again) are written for the person: those are shown
    in the service's words. Anything else gets the page's plain sentence."""
    detail = body.get("detail") if isinstance(body, dict) else None
    if status in (409, 503) and isinstance(detail, str) and detail.strip():
        text = detail.strip()[:300]
        return text[:1].upper() + text[1:]
    return _problem(status)


def _case_path(case_id, action: str = "") -> str | None:
    cid = str(case_id or "")
    return f"/v1/cases/{cid}{action}" if CASE_ID.match(cid) else None


def _seen_as(body: dict, email: str, tenant_id: str) -> bool:
    """Whether the service saw the signed-in person, in their company, and not someone else (the UI's own account)."""
    seen = str(body.get("email") or "").strip().lower()
    return bool(seen) and seen == email and body.get("tenant") == tenant_id


def _roles(body) -> list[str]:
    return [r for r in _list((body or {}).get("roles")) if isinstance(r, str)]


def offered_types(offer) -> list[str]:
    return [t for t in _list((offer or {}).get("types")) if _word(t) in CASE_TYPES]


def posh_units(offer) -> dict:
    posh = (offer or {}).get("posh")
    return {str(u): v for u, v in posh.items() if isinstance(v, dict)} if isinstance(posh, dict) else {}


# ---------------------------------------------------------------- who reads what
def has_queue_role(roles) -> bool:
    held = set(roles or ())
    queue_roles = {r for spec in QUEUES.values() for k in ("read", "status", "opt_in") for r in spec[k]}
    return bool(held & queue_roles) or any(str(r).startswith(IC_ROLE) for r in held)


def _on_ic(case: dict, email: str, held: set) -> bool:
    q = str(case.get("queue") or "")
    return (IC_ROLE + q[len(IC_QUEUE):] in held
            and email in [str(c).lower() for c in _list(case.get("chosen_contacts"))])


def in_my_queue(case: dict, email: str, roles) -> bool:
    """shared/cases.access's rule for a queue's reader: a POSH case only for the chosen Internal Committee members of
    its unit; any other case for its queue's roles, or for an opt_in role when the person chose to share it. A draft,
    or any case that was never opened, is in nobody's inbox."""
    if case.get("status") == "draft" or not case.get("opened_at"):
        return False
    held, email, q = set(roles or ()), (email or "").lower(), str(case.get("queue") or "")
    if q.startswith(IC_QUEUE):
        return _on_ic(case, email, held)
    spec = QUEUES.get(q)
    if not spec:
        return False
    return bool(held & set(spec["read"] + spec["status"])) or (
        bool(held & set(spec["opt_in"])) and case.get("people_ops_opt_in") is True)


def can_move(case: dict, email: str, roles) -> bool:
    """Whether the reader may change the case's status (the service answers 403 otherwise)."""
    held, email, q = set(roles or ()), (email or "").lower(), str(case.get("queue") or "")
    if q.startswith(IC_QUEUE):
        return _on_ic(case, email, held)
    return bool(held & set((QUEUES.get(q) or {}).get("status", ())))


# ---------------------------------------------------------------- showing things
_MD_SPECIAL = set("\\`*_{}[]()<>#+-.!|~$&:")


def _md(text) -> str:
    """Text shown as itself: Markdown's special characters escaped, so a summary or a contact cannot become a link, an
    image, a heading or a formula. Line breaks are kept."""
    return "".join("\\" + ch if ch in _MD_SPECIAL else ch for ch in str(text or "")).replace("\n", "  \n")


def _list(value) -> list:
    """A list from the service, or an empty one when it sent something else."""
    return value if isinstance(value, list) else []


def _word(value) -> str | None:
    """A value from the service used to look something up: a string, or nothing (never a list or a dict)."""
    return value if isinstance(value, str) else None


def _when(value) -> str:
    try:
        d = datetime.fromisoformat(str(value))
        d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        return d.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST")
    except (ValueError, OverflowError):
        return ""


def _day(value) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _ref(case: dict) -> str:
    return str(case.get("case_id") or "")[:8].upper()


def _owner_lines(case: dict) -> list[str]:
    """Who has the case, as the person who raised it sees it."""
    owner = case.get("owner") if isinstance(case.get("owner"), dict) else {}
    if str(case.get("queue") or "").startswith(IC_QUEUE):
        names = ", ".join(str(m.get("name") or m.get("email") or "") for m in _list(owner.get("members"))
                          if isinstance(m, dict))
        lc = owner.get("local_committee") if isinstance(owner.get("local_committee"), dict) else {}
        return [f"**Goes to:** the Internal Committee members you chose: {_md(names)}",
                f"**Local Committee:** {_md(lc.get('name'))}, {_md(lc.get('contact'))}" if lc.get("contact")
                else "**Local Committee:** not added yet. Please ask the People team."]
    contact = f" ({_md(owner.get('contact'))})" if owner.get("contact") else ""
    return [f"**Goes to:** {_md(owner.get('queue_name') or 'the team your company names')}{contact}"]


def _target(case: dict) -> None:
    """The target date, and beneath it the clock lines: whose date it is, and what the law says."""
    if case.get("due_at"):
        st.markdown(f"**Target date:** {_when(case['due_at'])}")
    for line in _list(case.get("clock")):
        st.caption(_md(line))


def _count(pair) -> tuple[int, int] | None:
    """A progress count from the service, [done, of], or None when it sent something else."""
    if isinstance(pair, list) and len(pair) == 2 and all(isinstance(n, int) and not isinstance(n, bool) for n in pair):
        return pair[0], pair[1]
    return None


def _casework_lines(case: dict) -> list[str]:
    """Where the Case Room has a case (its "casework" view, which the casework worker writes): the stage, how far it
    has come in counts, why it stopped, and the payroll case it was handed over as. Counts and the board's own words:
    never a fact or a figure of the case."""
    cw = case.get("casework") if isinstance(case.get("casework"), dict) else None
    if cw is None:
        return []
    stage = _word(cw.get("stage"))
    out = [f"**The Case Room:** {_md(CASEWORK_STAGES.get(stage, 'Being worked out'))}"
           + (f" (as of {_when(cw['updated_at'])})" if _when(cw.get("updated_at")) else "")]
    p = cw.get("progress") if isinstance(cw.get("progress"), dict) else {}
    lines, finds = _count(p.get("lines")), _count(p.get("finds"))
    parts = ([f"{lines[0]} of {lines[1]} lines"] if lines else []) + (
        [f"{finds[0]} of {finds[1]} clauses and sections found"] if finds else [])
    if parts:
        out.append("**Worked out so far:** " + ", ".join(parts))
    if cw.get("stop") and stage not in ("handed_over", "shadow", "working", "queued"):
        out.append(f"**Why:** {_md(cw['stop'])}")
    handover = cw.get("handover") if isinstance(cw.get("handover"), dict) else {}
    if handover.get("written") and CASE_ID.match(str(handover.get("key") or "")):
        out.append(f"**Handed over to payroll as:** case reference {_ref({'case_id': handover['key']})}")
    return out


def _settlement_lines(case: dict) -> list[str]:
    """The signed settlement a payroll case carries (the Case Room's hand-over): who signed it, what is paid now and
    what waits for a ruling, its clocks, and the statement as the Case Room wrote it."""
    s = case.get("settlement") if isinstance(case.get("settlement"), dict) else None
    if s is None:
        return []
    def words(items) -> str:
        return ", ".join(_md(i.replace("_", " ")) for i in _list(items) if isinstance(i, str))

    out = [f"**Settlement signed by:** {_md(s.get('signed_by'))}"]
    if words(s.get("pay_now")):
        out.append(f"**Paid now:** {words(s.get('pay_now'))}")
    if words(s.get("dispute")):
        out.append(f"**Waits for a ruling:** {words(s.get('dispute'))}")
    for c in _list(s.get("clocks")):
        if isinstance(c, dict) and _word(c.get("clock")) and c.get("due"):
            out.append(f"**{_md(c['clock'].replace('_', ' ').capitalize())}:** by {_md(c['due'])}"
                       + (f" ({_md(c['cites'])})" if _word(c.get("cites")) else ""))
    if _word(s.get("statement")):
        out.append("**The statement:**  \n" + _md(s["statement"]))
    return out


def _case_room(case: dict) -> None:
    """The Case Room's lines for a case, when it carries any: its progress, and the settlement it handed over."""
    lines = _casework_lines(case) + _settlement_lines(case)
    if lines:
        st.markdown("  \n".join(lines))


def _person_view(case: dict) -> None:
    """A case as the person who raised it reads it: who has it, the target date and its clock, the Case Room's lines,
    and the law."""
    for line in _owner_lines(case):
        st.markdown(line)
    _target(case)
    _case_room(case)
    basis = [b for b in _list(case.get("basis")) if isinstance(b, dict)]
    if basis:
        st.markdown("**The law it rests on:**  \n" + "  \n".join(
            _md(b.get("instrument")) + (", " + _md(b.get("section")) if b.get("section") else "")
            + ": " + _md(b.get("says"))
            + (f" [Read it]({b['url']})" if LAW_URL.match(str(b.get("url") or "")) else "") for b in basis))


# ---------------------------------------------------------------- Tell the Desk
def tell_section(types: list[str]) -> None:
    st.subheader("Tell the Desk")
    with st.form("desk_tell", clear_on_submit=True):
        text = st.text_area("What do you need help with?", max_chars=QUESTION_MAX, height=100,
                            placeholder="For example: I want to talk to someone in HR.")
        sent = st.form_submit_button("Send")
    if sent and text and text.strip():
        _tell(text, types)


def _tell(text: str, types: list[str]) -> None:
    ss = st.session_state
    ss.pop("desk_reply", None)
    status, body = _api("POST", "/v1/chat", {"question": text, "session_id": ss.desk_session, "brain": "direct"},
                        timeout=CHAT_TIMEOUT_S)
    if status != 200 or not isinstance(body, dict):
        st.error(_problem(status))           # never the service's words: a 422 can repeat what was typed
        return
    gate = body.get("brain") == "desk_gate"   # model "none" for a rule, the check's model when the check found it
    offer = body.get("case_offer") if gate and isinstance(body.get("case_offer"), dict) else {}
    cites = body.get("citations")
    ss.desk_reply = {"gate": gate, "checked": gate and body.get("model") != "none",
                     "answer": str(body.get("answer") or ""),
                     "citations": [c for c in cites if isinstance(c, dict)] if isinstance(cites, list) and not gate
                     else [],
                     "offered": offer.get("case_type") if _word(offer.get("case_type")) in CASE_TYPES else None}
    if ss.desk_reply["offered"] == "posh" and "posh" in types:
        ss["desk_kind"] = "posh"             # the POSH card at once: Raise a case below draws its chooser after this


def reply_section(types: list[str]) -> None:
    ss = st.session_state
    r = ss.get("desk_reply")
    if not r:
        return
    with st.container(border=True):
        if r["gate"]:
            st.markdown(_md(r["answer"]))     # the chat door's fixed reply, as it came
            used = ("An AI model read your message only to decide that it should go to a person; it wrote nothing."
                    if r.get("checked") else "No AI model was used.")
            st.caption(f"This is a fixed reply. {used} To reach a person, raise the case below. "
                       "A case does not include what you typed here.")
            kind = r.get("offered")
            if kind in START and kind in types:
                if st.button(START[kind], key="desk_start"):
                    ss["desk_kind"] = kind   # before Raise a case draws its chooser
            elif kind and kind not in types:
                st.caption("Your company has not set up this kind of case here yet. Please contact the People team "
                           "directly.")
            return
        try:
            cited = [_as_source(c) for c in r["citations"]]
        except Exception:  # noqa: BLE001 - a citation the page cannot read is left out, never shown as a traceback
            cited = []
        shown = False
        if cited:                            # as the Chat page shows a reply from the chat service
            try:
                render_with_citations(html.escape(r["answer"], quote=False), cited)
                shown = True
            except Exception:  # noqa: BLE001 - shown plainly instead
                shown = False
        if not shown:
            st.markdown(r["answer"])
        st.caption("DocuMind's answer from your company's documents. If you need a person, raise a case below.")


# ---------------------------------------------------------------- Raise a case
def raise_section(offer, problem: str = "") -> None:
    """The kinds the offer lists, a draft waiting to be sent, and the form or card for the kind chosen. Without an
    offer, one plain line says why."""
    ss = st.session_state
    st.subheader("Raise a case")
    if offer is None:
        st.info(problem)
        return
    st.caption("A case goes to the people your company or the law names to handle it.")
    draft = ss.get("desk_draft")
    if draft:
        draft_view(draft)
    types = offered_types(offer)
    if not types:
        st.info("Your company has not set up any kind of case here yet. Please contact the People team directly.")
        return
    if ss.get("desk_kind") not in (None, *types):
        ss.pop("desk_kind", None)            # a kind no longer offered: the chooser starts empty
    kind = st.selectbox("What is it about?", types, index=None, format_func=CASE_TYPES.get, placeholder="Choose one",
                        key="desk_kind")
    if kind == "posh":
        posh_card(posh_units(offer))
    elif kind and draft:
        st.caption("Send or cancel the request above before you start another.")
    elif kind:
        new_case_form(kind)


def posh_card(units: dict) -> None:
    """The office, its Internal Committee members and their contacts, and the Local Committee, always shown. The record
    holds the person, the office and the chosen members; nothing typed on this page reaches it."""
    ss = st.session_state
    with st.container(border=True):
        st.markdown("**Sexual harassment at work**")
        st.markdown("Choose your office and the Internal Committee members you want to contact. You decide what to "
                    "tell them.")
        if not units:
            st.warning("Your company's committee contacts could not be shown just now. Please ask the People team "
                       "how to reach your Internal Committee, or contact the Local Committee of your district.")
            return
        if ss.get("desk_posh_unit") not in (None, *units):
            ss.pop("desk_posh_unit", None)
        unit = st.selectbox("Your office", list(units), format_func=lambda u: str(units[u].get("name") or u),
                            key="desk_posh_unit")
        members = [m for m in _list(units[unit].get("members")) if isinstance(m, dict) and m.get("email")]
        names = {str(m["email"]).lower(): f"{m.get('name') or m['email']} ({m['email']})" for m in members}
        st.markdown("**Internal Committee for this office:**  \n" + ("  \n".join(_md(n) for n in names.values())
                                                                   or "not added yet. Please ask the People team."))
        lc = units[unit].get("local_committee") if isinstance(units[unit].get("local_committee"), dict) else {}
        if lc.get("contact"):
            st.markdown(f"**Local Committee:** {_md(lc.get('name'))}  \n**Contact:** {_md(lc['contact'])}")
        else:
            st.markdown("**Local Committee:** not added yet. Please ask the People team.")
        done = ss.get("desk_posh_done")
        if isinstance(done, dict) and done.get("unit") == unit:
            st.success(f"Recorded. Your case reference is {_ref(done['view'])}.")
            _person_view(done["view"])
            if st.button("Record another", key="desk_posh_another"):
                ss.pop("desk_posh_done", None)
                ss.pop("desk_posh_tokens", None)
                st.rerun()
            return
        with st.form("desk_posh"):
            chosen = st.multiselect("Internal Committee members to contact", list(names), format_func=names.get,
                                    placeholder="Choose one or more", key=f"desk_posh_members_{unit}")
            st.caption(POSH_KEEPS)
            go = st.form_submit_button("Create a confidential record", type="primary")
        if go:
            _record_posh(unit, chosen)


def _record_posh(unit: str, chosen) -> None:
    ss = st.session_state
    chosen = sorted(str(c) for c in chosen or [])
    if not chosen:
        st.error("Choose at least one member to contact.")
        return
    # One token per office and choice of members until "Record another": the same press twice opens one case.
    tokens = ss.setdefault("desk_posh_tokens", {})
    token = tokens.setdefault(f"{unit}|{','.join(chosen)}", secrets.token_urlsafe(16))
    status, body = _api("POST", "/v1/cases", {"case_type": "posh", "unit": unit, "contacts": chosen, "token": token})
    if status == 200 and isinstance(body, dict) and _case_path(body.get("case_id")):
        ss.desk_posh_done = {"unit": unit, "view": body}
        st.rerun()
    else:
        st.error(_posh_problem(status, body))


def new_case_form(kind: str) -> None:
    refill = st.session_state.get("desk_refill")
    refill = refill if isinstance(refill, dict) and refill.get("kind") == kind else {}
    with st.form(f"desk_new_{kind}"):
        summary = st.text_area("In your own words (you can change this before sending)",
                               value=str(refill.get("summary") or ""), max_chars=SUMMARY_MAX, height=120)
        last_day = (st.date_input("Your last working day", value=_day(refill.get("last_working_day")),
                                  format="DD/MM/YYYY") if kind == "exit_dues" else None)
        share = (st.checkbox("Also share this with the HR team", value=bool(refill.get("share")))
                 if kind == "grievance" else False)
        go = st.form_submit_button("Next: check it before sending")
    if go:
        _draft(kind, summary, last_day, share)


def _draft(kind: str, summary, last_day, share) -> None:
    ss = st.session_state
    body = {"case_type": kind}
    if summary and summary.strip():
        body["summary"] = summary.strip()
    if last_day:
        body["last_working_day"] = last_day.isoformat()
    if share:
        body["people_ops_opt_in"] = True
    status, out = _api("POST", "/v1/cases", body)
    if status == 200 and isinstance(out, dict) and out.get("status") == "draft" and _case_path(out.get("case_id")):
        ss.pop("desk_refill", None)
        ss.desk_draft = {"view": out, "token": secrets.token_urlsafe(16)}
        st.rerun()
    else:
        st.error(_problem(status, "draft"))


def draft_view(draft: dict) -> None:
    v = draft["view"]
    with st.container(border=True):
        st.markdown(f"**{_md(CASE_NAMES.get(_word(v.get('case_type')), 'Your request'))}**: not sent yet")
        _person_view(v)
        with st.form("desk_draft_form"):     # session_state's "desk_draft" holds the draft; a form may not share its key
            summary = st.text_area("In your own words (you can change this)", value=str(v.get("summary") or ""),
                                   max_chars=SUMMARY_MAX, height=140)
            share = (st.checkbox("Also share this with the HR team", value=bool(v.get("people_ops_opt_in")))
                     if v.get("case_type") == "grievance" else None)
            send = st.form_submit_button("Send", type="primary")
            cancel = st.form_submit_button("Cancel this request")
        until = _when(v.get("expire_at"))
        st.caption("Nothing is sent until you press Send. This draft is kept for 30 minutes"
                   + (f", until {until}." if until else "."))
    if send:
        _confirm(draft, summary, share)
    elif cancel:
        _cancel(draft)


def _confirm(draft: dict, summary, share) -> None:
    ss = st.session_state
    v = draft["view"]
    body = {"token": draft["token"], "summary": str(summary or "").strip()}
    if share is not None:
        body["people_ops_opt_in"] = bool(share)
    status, out = _api("POST", _case_path(v["case_id"], "/confirm"), body)
    if status == 200 and isinstance(out, dict) and out.get("status") not in (None, "draft"):
        ss.pop("desk_draft", None)
        ss.desk_flash = ("ok", f"Sent. Your case reference is {_ref(out)}. You can follow it under Your cases.")
        st.rerun()
    elif status in GONE:                     # expired, or gone: the person's words and kind come back in the form
        ss.pop("desk_draft", None)
        ss.desk_refill = {"kind": v.get("case_type"), "summary": str(summary or ""), "share": bool(share),
                          "last_working_day": v.get("last_working_day")}
        ss["desk_kind"] = v.get("case_type")  # Raise a case draws its chooser after the draft
        ss.desk_flash = ("error", GONE[status] + " Your words are below: check them and press Next to send them again.")
        st.rerun()
    else:
        st.error(_problem(status, "send"))


def _cancel(draft: dict) -> None:
    ss = st.session_state
    status, out = _api("POST", _case_path(draft["view"]["case_id"], "/cancel"))
    if status in (200, 404):
        ss.pop("desk_draft", None)
        opened = isinstance(out, dict) and out.get("opened_at")     # sent after all (a reply that never arrived)
        ss.desk_flash = ("ok", "Withdrawn. The team sees that you withdrew it." if opened
                         else "Cancelled. Nothing was sent.")
        st.rerun()
    else:
        st.error(_problem(status, "cancel"))


# ---------------------------------------------------------------- your cases, your inbox
def mine_section(rows) -> None:
    rows = [c for c in _list(rows) if isinstance(c, dict)]
    if not rows:
        return
    st.subheader("Your cases")
    for c in rows:
        name, state = CASE_NAMES.get(_word(c.get("case_type")), "Case"), STATUS.get(_word(c.get("status")), "Sent")
        with st.expander(f"{name}. Status: {state}"):
            st.caption(f"Reference {_ref(c)}, sent {_when(c.get('opened_at') or c.get('created_at'))}")
            _person_view(c)


def inbox_section(rows, email: str, roles, tenant_id: str | None = None, switch=None) -> None:
    """Only the cases of the queues the reader's roles read, open ones first as the service lists them; who raised
    each is shown to that queue alone. switch is the company's casework switch, as GET /v1/cases names it."""
    rows = [c for c in _list(rows) if isinstance(c, dict) and in_my_queue(c, email, roles)]
    st.subheader("Your inbox")
    st.caption("Cases sent to a team you are on. Open cases come first.")
    if not rows:
        st.info("Nothing is waiting for you.")
        return
    for c in rows:
        with st.container(border=True):
            st.markdown(f"**{_md(CASE_NAMES.get(_word(c.get('case_type')), 'Case'))}**  \nStatus: "
                        f"{STATUS.get(_word(c.get('status')), '')}. Reference {_ref(c)}.")
            lines = [f"**Raised by:** {_md(c.get('requester'))}",
                     f"**Sent:** {_when(c.get('opened_at') or c.get('created_at'))}"]
            if str(c.get("queue") or "").startswith(IC_QUEUE):
                owner = c.get("owner") if isinstance(c.get("owner"), dict) else {}
                lines.append(f"**Office:** {_md(c.get('unit'))}")
                lines.append("**Members chosen:** " + _md(", ".join(str(m.get("name") or m.get("email") or "")
                                                                  for m in _list(owner.get("members"))
                                                                  if isinstance(m, dict))))
            if c.get("case_type") == "grievance" and c.get("people_ops_opt_in") is True:
                lines.append("**Shared with the HR team:** yes")
            if c.get("last_working_day"):
                lines.append(f"**Last working day:** {_md(c['last_working_day'])}")
            st.markdown("  \n".join(lines))
            _target(c)
            _case_room(c)
            if c.get("summary"):
                st.markdown("**In their words:**  \n" + _md(c["summary"]))
            nxt = NEXT.get(_word(c.get("status")))
            path = _case_path(c.get("case_id"), "/status")
            if nxt and path and can_move(c, email, roles):
                with st.form(f"desk_move_{c['case_id']}"):
                    to = st.selectbox("Change the status to", list(nxt), format_func=MOVE.get,
                                      key=f"desk_to_{c['case_id']}")
                    go = st.form_submit_button("Update")
                if go:
                    _move(path, to)
            case_room_steps(c, email, roles, tenant_id, switch)


def _move(path: str, to: str) -> None:
    status, out = _api("POST", path, {"status": to})
    if status == 200:
        st.session_state.desk_flash = ("ok", f"Updated: {MOVE.get(to, to)}.")
        st.rerun()
    else:
        st.error(_problem(status, "move"))


# ---------------------------------------------------------------- the Case Room's human steps
def case_room_steps(case: dict, email: str, roles, tenant_id, switch) -> None:
    """On a leaver's exit-dues case in the payroll queue: Start the Case Room for a payroll person who is not the leaver,
    while the switch is on and the Case Room does not have the case yet; and, to the payroll queue's readers, the facts
    it waits for, or what the plan review or the sign-off asks. Nothing for anyone else, nor on the Case Room's own
    hand-over. A ruling is not asked here: a legal reviewer reads it under Rulings the Case Room asks for."""
    path = _case_path(case.get("case_id"), "/casework")
    if (path is None or case.get("case_type") != "exit_dues" or case.get("queue") != "payroll"
            or case.get("source") == "casework"):
        return
    held = set(_list(roles))
    cw = case.get("casework") if isinstance(case.get("casework"), dict) else None
    if cw is None:
        if (PAYROLL in held and switch == "on" and _word(case.get("status")) in ACTIVE
                and str(case.get("requester") or "").lower() != email):
            start_form(case)
        return
    if cw.get("stage") == "needs_fact" and held & set(QUEUES["payroll"]["read"]):
        fact_card(case, email, tenant_id)
    elif cw.get("stage") == "awaiting_sign_off" and held & set(QUEUES["payroll"]["read"]):
        sign_off_card(case, email, tenant_id)
    elif cw.get("stage") == "awaiting_plan_review" and held & set(QUEUES["payroll"]["read"]):
        plan_review_card(case, email, tenant_id)


def _fact_input(name: str, key: str, value=None):
    """One fact's widget, asked in plain words (FACTS), in its kind's own input: an event or a state chosen, a date,
    the grade typed, a whole number, a flag answered Yes or No."""
    label = FACTS[name]
    if name == "event":
        return st.selectbox(label, list(EXIT_EVENTS), index=None, format_func=EXIT_EVENTS.get, placeholder="Choose one",
                            key=key)
    if name == "state":
        return st.selectbox(label, list(STATES), index=None, placeholder="Choose one", key=key)
    if name in ("last_working_day", "ack_date"):
        return st.date_input(label, value=value, format="DD/MM/YYYY", key=key)
    if name == "grade":
        return st.text_input(label, max_chars=16, key=key)
    if name in FLAGS:
        return st.radio(label, list(YES_NO), index=None, horizontal=True, key=key)
    return st.number_input(label, min_value=0, max_value=TOPS[name], value=None, step=1, key=key)


def _fact_value(name: str, value):
    """A fact as the routes take it, or None when it was not given: a flag true or false, a date as YYYY-MM-DD, text
    without its spaces."""
    if isinstance(value, str):
        value = value.strip() or None
    if value is None:
        return None
    if name in FLAGS:
        return value == "Yes"
    return value.isoformat() if isinstance(value, date) else value


def start_form(case: dict) -> None:
    """Every fact the Case Room works from, each one asked, and what is proposed on the case; the last working day the
    leaver gave is filled in."""
    cid = case["case_id"]
    with st.expander("Start the Case Room on this case"):
        st.caption("The Case Room works out the full and final settlement from the facts you confirm here, and a "
                   "second payroll person signs it before anything reaches payroll. Give every fact: the Case Room "
                   "never guesses one.")
        with st.form(f"desk_cw_start_{cid}"):
            v = {name: _fact_input(name, f"desk_cw_{KEYS.get(name, name)}_{cid}",
                                   _day(case.get("last_working_day")) if name == "last_working_day" else None)
                 for name in FACTS}
            st.markdown("**What is proposed on the case, if anything.** The Case Room never pays or deducts a "
                        "proposal: each goes to the person who decides it, and the wages are paid on time meanwhile. "
                        "A deduction or a hold may wait for a legal reviewer's ruling after the wages are handed over.")
            p = {}
            for i in range(1, DEDUCTION_ROWS + 1):
                p[f"head_{i}"] = st.selectbox(f"Deduction {i} you propose: what it recovers", list(DEDUCTION_HEADS),
                                              index=None, format_func=DEDUCTION_HEADS.get, placeholder="None",
                                              key=f"desk_cw_head_{i}_{cid}")
                p[f"amount_{i}"] = st.number_input(f"Deduction {i}: the amount, in whole rupees", min_value=0,
                                                   max_value=TOPS["monthly_wage"], value=None, step=1,
                                                   key=f"desk_cw_amount_{i}_{cid}")
            p["hold"] = st.checkbox(PROPOSE["hold"], key=f"desk_cw_hold_{cid}")
            for name in ("set_off", "cap"):
                p[name] = st.number_input(PROPOSE[name], min_value=0, max_value=TOPS["leave_balance"], value=None,
                                          step=1, key=f"desk_cw_{name}_{cid}")
            go = st.form_submit_button("Start the Case Room", type="primary")
    if go:
        _start(cid, v, p)


def facts_body(v: dict) -> tuple[dict, list[str]]:
    """The facts as POST /v1/cases/{id}/casework takes them, and the plain names of those still missing: an
    acknowledgement's date on a resignation only, a term's expiry on a fixed term only (shared/ff_case.unconfirmed)."""
    out, missing = {}, []
    resigned, fixed = v.get("event") == "resignation", v.get("fixed_term") == "Yes"
    for name in FACTS:
        if (name == "ack_date" and not resigned) or (name == "term_expired" and not fixed):
            continue
        value = _fact_value(name, v.get(name))
        if value is None:
            missing.append(FACTS[name])
        else:
            out[name] = value
    return out, missing


def proposals_body(p: dict, event) -> tuple[list[dict], list[str]]:
    """What is proposed, as POST /v1/cases/{id}/casework takes it (its kinds: shared/ff_case.PROPOSALS), and what stops
    it, in plain words: a deduction with no amount or none chosen, a head chosen twice, a set-off on an exit that is not
    a resignation. Who proposed each is the form's words, never sent."""
    out, problems, heads = [], [], []
    for i in range(1, DEDUCTION_ROWS + 1):
        head, amount = p.get(f"head_{i}"), p.get(f"amount_{i}")
        if head is None and not amount:
            continue
        if head is None or not amount:
            problems.append(f"deduction {i} needs both what it recovers and an amount above 0")
        elif head in heads:
            problems.append(f"{DEDUCTION_HEADS.get(head, head)} is chosen twice: one deduction for each")
        else:
            heads.append(head)
            out.append({"kind": "deduction", "head": head, "amount": int(amount)})
    if p.get("hold"):
        out.append({"kind": "hold_until_clearance"})
    if p.get("set_off") and event != "resignation":
        problems.append("leave is set off against the notice of a resignation only")
    elif p.get("set_off"):
        out.append({"kind": "set_off_leave", "days": int(p["set_off"])})
    if p.get("cap"):
        out.append({"kind": "stated_cap", "value": int(p["cap"])})
    return out, problems


def _start(cid: str, v: dict, p: dict | None = None) -> None:
    body, missing = facts_body(v)
    if missing:
        st.error("Please give every fact before you start: " + "; ".join(missing) + ".")
        return
    proposed, problems = proposals_body(p or {}, v.get("event"))
    if problems:
        st.error("Please check what you propose: " + "; ".join(problems) + ".")
        return
    status, out = _api("POST", _case_path(cid, "/casework"), {"facts": body, "proposed": proposed})
    if status == 200:
        st.session_state.desk_flash = ("ok", "Started. The Case Room is working out the settlement; a second payroll "
                                             "person signs it before anything reaches payroll.")
        st.rerun()
    else:
        st.error(_problem(status, "casework_start"))


def _casework_view(case: dict, email: str, tenant_id) -> dict | None:
    """GET /v1/cases/{id}/casework, kept in the session while the Case Room's view of the case is unchanged, so a tick
    box does not call the service again. None, with a plain line drawn, when there is nothing to show."""
    ss = st.session_state
    kept = ss.setdefault("desk_cw_views", {})
    cid, seen = case["case_id"], str((case.get("casework") or {}).get("updated_at") or "")
    if cid in kept and kept[cid][0] == seen:
        return kept[cid][1]
    status, out = _api("GET", _case_path(cid, "/casework"))
    if status != 200 or not isinstance(out, dict):
        st.caption("The Case Room's statement could not be loaded just now. Please try again in a minute.")
        return None
    if not _seen_as(out, email, tenant_id):
        st.warning(SIGN_IN)
        return None
    kept[cid] = (seen, out)
    return out


def _ack_label(b: dict) -> str:
    return f"I acknowledge {_md(b.get('finding'))}"


def _fact_text(name: str, value) -> str:
    """A confirmed fact in plain words: the event's name, a flag as Yes or No, anything else as itself."""
    if name == "event" and _word(value) in EXIT_EVENTS:
        return EXIT_EVENTS[value]
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


def _proposal_text(p: dict) -> str | None:
    """A proposal on the case in plain words, with who proposed it (PROPOSED); None for one the page does not know."""
    kind = _word(p.get("kind"))
    if kind not in PROPOSED:
        return None
    said = {"deduction": f": {DEDUCTION_HEADS.get(_word(p.get('head')) or '', p.get('head'))}, {p.get('amount')} "
                         "rupees", "set_off_leave": f": {p.get('days')} days",
            "stated_cap": f": {p.get('value')} days, for the handbook's {p.get('clause')}"}.get(kind, "")
    return PROPOSED[kind] + said


def sign_off_card(case: dict, email: str, tenant_id) -> None:
    """What the Case Room asks the second payroll person: the facts confirmed, the statement, what is paid now and what
    waits for a ruling, its findings and each blocking finding. Approve stays disabled until every blocking finding is
    acknowledged; sending it back needs a reason."""
    view = _casework_view(case, email, tenant_id)
    seat = view.get("seat") if isinstance(view, dict) and isinstance(view.get("seat"), dict) else None
    if seat is None:
        return
    cid = case["case_id"]
    with st.container(border=True):
        st.markdown("**The Case Room's statement, for a second payroll person's sign-off**")
        lines = [f"**Started by:** {_md(view.get('opened_by'))}" + (" (you)" if view.get("opened_by_you") else "")]
        if _word(seat.get("due_by")):
            lines.append(f"**Sign by:** {_md(seat['due_by'])}, the day the final wages are due")
        facts = view.get("facts") if isinstance(view.get("facts"), dict) else {}
        shown = [f"{_md(FACTS[k].split(' (')[0].rstrip('?'))}: {_md(_fact_text(k, facts[k]))}" for k in FACTS
                 if k in facts]
        if shown:
            lines.append("**The facts confirmed:**  \n" + "  \n".join(shown))
        proposed = [t for t in (_proposal_text(x) for x in _list(view.get("proposed")) if isinstance(x, dict)) if t]
        if proposed:
            lines.append("**Proposed on the case (never paid or deducted until a person decides):**  \n"
                         + "  \n".join(_md(t) for t in proposed))
        st.markdown("  \n".join(lines))
        if _word(seat.get("statement")):
            st.markdown("**The statement:**  \n" + _md(seat["statement"]))
        tracks = seat.get("tracks") if isinstance(seat.get("tracks"), dict) else {}
        for key, said in (("pay_now", "Paid now"), ("dispute", "Waits for a ruling")):
            items = [_md(i.replace("_", " ")) for i in _list(tracks.get(key)) if isinstance(i, str)]
            if items:
                st.markdown(f"**{said}:** " + ", ".join(items))
        notes = [f"{_md(a.get('text'))} ({_md(a.get('kind'))})" for a in _list(seat.get("advocacy"))
                 if isinstance(a, dict) and a.get("kind") != "blocking" and _word(a.get("text"))]
        if notes:
            st.markdown("**The Advocate's notes for the employee:**  \n" + "  \n".join(notes))
        blocking = [b for b in _list(seat.get("blocking")) if isinstance(b, dict) and _word(b.get("id"))]
        for b in blocking:
            st.markdown(f"**Blocking finding {_md(b.get('finding'))}:** {_md(b.get('why'))}")
        if _word(seat.get("refused")):
            st.warning("The last answer given here was not taken: " + _md(seat["refused"]))
        if view.get("opened_by_you"):
            st.info("You started this case, so a second payroll person signs it.")
            return
        if view.get("pending"):
            st.info("An answer was sent. The Case Room is taking it up.")
            return
        if not view.get("can_sign"):
            st.caption("A payroll person who did not start this case signs it.")
            return
        acked = [b["id"] for b in blocking if st.checkbox(_ack_label(b), key=f"desk_cw_ack_{cid}_{b['id']}")]
        reason = st.text_area("Your reason (needed to send it back)", max_chars=1000, key=f"desk_cw_reason_{cid}")
        every = len(acked) == len(blocking)
        if not every:
            st.caption("Approve stays disabled until you acknowledge every blocking finding.")
        approve = st.button("Approve and sign", type="primary", disabled=not every, key=f"desk_cw_approve_{cid}")
        reject = st.button("Send it back", key=f"desk_cw_reject_{cid}")
    if approve and every:
        _sign(cid, "approve", reason, acked)
    elif reject:
        if str(reason or "").strip():
            _sign(cid, "reject", reason, [])
        else:
            st.error("Please give your reason for sending it back.")


def fact_card(case: dict, email: str, tenant_id) -> None:
    """What the Case Room waits for on a case opened without a fact it needs: the facts it asks for, in plain words, to
    the payroll queue's readers; to the person who opened the case, a form asking each, every one needed."""
    view = _casework_view(case, email, tenant_id)
    if not isinstance(view, dict):
        return
    cid, asked = case["case_id"], [k for k in _list(view.get("asked")) if k in FACTS]
    with st.container(border=True):
        st.markdown("**The Case Room waits for a fact to go on**")
        lines = [f"**Opened by:** {_md(view.get('opened_by'))}" + (" (you)" if view.get("opened_by_you") else "")]
        if asked:
            lines.append("**It asks for:** " + "; ".join(_md(FACTS[k]) for k in asked))
        st.markdown("  \n".join(lines))
        if view.get("pending"):
            st.info("The facts were sent. The Case Room is taking them up.")
            return
        if not view.get("can_supply"):
            st.caption("The person who opened this case gives the facts it asks for.")
            return
        with st.form(f"desk_cw_facts_{cid}"):
            v = {name: _fact_input(name, f"desk_cw_give_{name}_{cid}") for name in asked}
            go = st.form_submit_button("Give these facts", type="primary")
    if go:
        _supply(cid, v, asked)


def supplied_body(v: dict, asked) -> tuple[dict, list[str]]:
    """The facts the Case Room asks for, as POST /v1/cases/{id}/casework/facts takes them, and the plain names of those
    not given: it takes every one it asks for, and no other."""
    out, missing = {}, []
    for name in asked:
        value = _fact_value(name, v.get(name))
        if value is None:
            missing.append(FACTS[name])
        else:
            out[name] = value
    return out, missing


def _supply(cid: str, v: dict, asked) -> None:
    body, missing = supplied_body(v, asked)
    if missing:
        st.error("Please give every fact the Case Room asks for: " + "; ".join(missing) + ".")
        return
    status, out = _api("POST", _case_path(cid, "/casework/facts"), {"facts": body})
    st.session_state.setdefault("desk_cw_views", {}).pop(cid, None)
    if status == 200:
        st.session_state.desk_flash = ("ok", "Sent. The Case Room goes on from where it stopped; a second payroll "
                                             "person still signs the settlement.")
        st.rerun()
    else:
        st.error(_problem(status, "supply"))


def _sign(cid: str, decision: str, reason, acked: list) -> None:
    status, out = _api("POST", _case_path(cid, "/casework/sign"),
                       {"decision": decision, "reason": str(reason or "").strip(), "acknowledged": acked})
    st.session_state.setdefault("desk_cw_views", {}).pop(cid, None)
    if status == 200:
        st.session_state.desk_flash = ("ok", "Signed. The Case Room takes your answer up now." if decision == "approve"
                                       else "Sent back with your reason. The case shows that it was sent back at the "
                                            "sign-off.")
        st.rerun()
    else:
        st.error(_problem(status, "sign"))


def plan_review_card(case: dict, email: str, tenant_id) -> None:
    """What the Case Room asks the person who started the case: the steps its plan adds to the approved template.
    Approve runs the plan; sending it back, with a reason, runs the template unchanged. The payroll queue's other
    readers read it and do not answer it."""
    view = _casework_view(case, email, tenant_id)
    plan = view.get("plan") if isinstance(view, dict) and isinstance(view.get("plan"), dict) else None
    if plan is None:
        return
    cid = case["case_id"]
    with st.container(border=True):
        st.markdown("**The Case Room's plan departs from the approved template**")
        lines = [f"**Started by:** {_md(view.get('opened_by'))}" + (" (you)" if view.get("opened_by_you") else "")]
        if _word(plan.get("due_by")):
            lines.append(f"**Review by:** {_md(plan['due_by'])}, the first working day after the acknowledgement")
        added = [_md(d) for d in _list(plan.get("departures")) if isinstance(d, str)]
        if added:
            lines.append("**What it adds:**  \n" + "  \n".join(added))
        st.markdown("  \n".join(lines))
        st.caption("Approve, and the Case Room runs its plan. Send it back with your reason, and it runs the approved "
                   "template unchanged.")
        if _word(plan.get("refused")):
            st.warning("The last answer given here was not taken: " + _md(plan["refused"]))
        if view.get("pending"):
            st.info("An answer was sent. The Case Room is taking it up.")
            return
        if not view.get("can_review"):
            st.caption("The person who started this case reviews its plan.")
            return
        reason = st.text_area("Your reason (needed to send the plan back)", max_chars=1000,
                              key=f"desk_cw_plan_reason_{cid}")
        approve = st.button("Approve the plan", type="primary", key=f"desk_cw_plan_ok_{cid}")
        reject = st.button("Send it back: run the template", key=f"desk_cw_plan_no_{cid}")
    if approve:
        _review(cid, "approve", reason)
    elif reject:
        if str(reason or "").strip():
            _review(cid, "reject", reason)
        else:
            st.error("Please give your reason for sending the plan back.")


def _review(cid: str, decision: str, reason) -> None:
    status, out = _api("POST", _case_path(cid, "/casework/review"),
                       {"decision": decision, "reason": str(reason or "").strip()})
    st.session_state.setdefault("desk_cw_views", {}).pop(cid, None)
    if status == 200:
        st.session_state.desk_flash = ("ok", "Approved. The Case Room runs its plan now." if decision == "approve"
                                       else "Sent back with your reason. The Case Room runs the approved template.")
        st.rerun()
    else:
        st.error(_problem(status, "review"))


# ---------------------------------------------------------------- a legal reviewer's rulings
def rulings_section(email: str, tenant_id) -> None:
    """For a legal reviewer (grc_member): the company's contested points waiting for a ruling, each with what the
    seat asks and nothing of the case but its reference."""
    st.subheader("Rulings the Case Room asks for")
    st.caption("Points of law the Case Room's Bench could not settle on a leaver's exit-dues case. Choose one reading "
               "of each, with your reason; everything else about the case stays with payroll.")
    status, got = _api("GET", "/v1/casework/rulings")
    if status != 200 or not isinstance(got, dict):
        st.caption("The rulings could not be loaded just now. Please try again in a minute.")
        return
    if not _seen_as(got, email, tenant_id):
        st.warning(SIGN_IN)
        return
    items = [r for r in _list(got.get("rulings")) if isinstance(r, dict) and _case_path(r.get("case_id"))]
    if not items:
        st.caption("No point waits for a ruling.")
    for r in items:
        ruling_card(r, _word(got.get("switch")))
    if got.get("more") is True:
        st.caption("Only the first rulings are shown here. Some others are not.")


def _reading_lines(c: dict, votes: dict, favourable) -> list[str]:
    """One candidate reading: what it says, its basis, who reads it so, its quotes, the Bench's samples for it, and
    whether it is the reading more favourable to the employee."""
    out = [f"**Reading {_md(c['id'].replace('_', ' '))}:** {_md(c.get('says'))}"]
    if _word(c.get("basis")):
        out.append(f"Basis: {_md(c['basis'])}")
    by = [_md(b) for b in _list(c.get("by")) if isinstance(b, str) and b.strip()]
    if by:
        out.append("Read so by: " + "; ".join(by))
    out += [f"Quoted: {_md(q)}" for q in _list(c.get("quotes")) if isinstance(q, str) and q.strip()]
    n = votes.get(c["id"])
    if isinstance(n, int) and not isinstance(n, bool):
        out.append(f"The Bench's samples that chose it: {n}")
    if c["id"] == favourable:
        out.append("This is the reading more favourable to the employee.")
    return out


def ruling_card(r: dict, switch) -> None:
    """One contested point: the question, each reading with its basis, the Bench's votes and the evidence, and the date
    to rule by; then one reading chosen, with a reason. The case is shown by its reference alone."""
    cid, point = r["case_id"], _word(r.get("point")) or ""
    readings = [c for c in _list(r.get("candidates")) if isinstance(c, dict) and _word(c.get("id"))]
    votes = r.get("votes") if isinstance(r.get("votes"), dict) else {}
    with st.container(border=True):
        lines = [f"**Case reference:** {_ref(r)}", f"**The point:** {_md(point.replace('_', ' '))}",
                 f"**Rule by:** {_md(r['due_by'])}, the day the gratuity is due" if _word(r.get("due_by"))
                 else "**Rule by:** no statutory clock waits for this ruling"]
        if _word(r.get("question")):
            lines.append(f"**The question:** {_md(r['question'])}")
        if _word(r.get("basis")):
            lines.append(f"**It rests on:** {_md(r['basis'])}")
        st.markdown("  \n".join(lines))
        for c in readings:
            st.markdown("  \n".join(_reading_lines(c, votes, r.get("favourable"))))
        evidence = [e for e in _list(r.get("evidence")) if isinstance(e, dict) and _word(e.get("quote"))]
        if evidence:
            st.markdown("**The evidence on the board:**  \n" + "  \n".join(
                f"{_md(str(e.get('claim') or '').replace('_', ' '))}: {_md(e['quote'])}" for e in evidence))
        if _word(r.get("refused")):
            st.warning("The last ruling given here was not taken: " + _md(r["refused"]))
        if r.get("pending"):
            st.info("A ruling was sent. The Case Room is taking it up.")
            return
        if not r.get("can_rule"):
            st.caption("Casework is off for your company, so the Case Room takes no ruling now." if switch == "off"
                       else "This point cannot be ruled on here just now.")
            return
        with st.form(f"desk_cw_rule_{cid}"):
            chosen = st.radio("Your ruling", [c["id"] for c in readings], index=None,
                              format_func=lambda i: i.replace("_", " "), key=f"desk_cw_reading_{cid}")
            reason = st.text_area("Your reason", max_chars=1000, key=f"desk_cw_rule_reason_{cid}")
            go = st.form_submit_button("Rule on this point", type="primary")
    if go:
        _rule(cid, point, chosen, reason)


def _rule(cid: str, point: str, reading, reason) -> None:
    reading, reason = _word(reading), str(reason or "").strip()
    if not reading or not reason:
        st.error("Please choose one reading and give your reason.")
        return
    status, out = _api("POST", _case_path(cid, "/casework/rule"), {"point": point, "reading": reading, "reason": reason})
    if status == 200:
        st.session_state.desk_flash = ("ok", "Ruled. The Case Room takes your ruling up now.")
        st.rerun()
    else:
        st.error(_problem(status, "rule"))


def routed_half(tenant_id: str, offer: dict) -> None:
    """The routed Desk (workshop lesson 10.4), for an employee while the tenant's desk_route is on or single, in place
    of Tell the Desk. desk_page() draws it before Raise a case, so a reply can open the POSH card or show its draft
    there."""
    if (not isinstance(offer, dict) or EMPLOYEE not in _roles(offer) or _word(offer.get("desk_route"))
            not in ROUTED_MODES):
        return
    ss = st.session_state
    st.subheader("Ask the Desk")
    st.caption("DocuMind sends your question to the desk that answers it: your company's handbook, the law, or a "
               "person.")
    with st.form("desk_ask", clear_on_submit=True):
        text = st.text_area("Your question", max_chars=QUESTION_MAX, height=100,
                            placeholder="For example: How many days of notice do I give when I resign?")
        sent = st.form_submit_button("Ask")
    if sent and text and text.strip():
        _ask({"question": text}, offer, tenant_id)
    r = ss.get("desk_routed")
    if isinstance(r, dict):
        routed_reply(r, offer, tenant_id)


def _ask(body: dict, offer: dict, tenant_id: str) -> bool:
    """One turn: POST /v1/desk with the page's Desk session and the draft it shows. Only the reply is kept. False,
    with a plain line drawn, when there is no reply to show."""
    ss = st.session_state
    ss.pop("desk_routed", None)
    session = ss.get("desk_session") or uuid.uuid4().hex[:12]
    ss.desk_session = session
    body = {**body, "session_id": session}
    draft = ss.get("desk_draft")
    view = draft.get("view") if isinstance(draft, dict) and isinstance(draft.get("view"), dict) else {}
    if _case_path(view.get("case_id")):
        body["draft_id"] = view["case_id"]
    status, out = _api("POST", "/v1/desk", body, timeout=CHAT_TIMEOUT_S)
    if status != 200 or not isinstance(out, dict):
        st.error(ASK_PROBLEM.get(status) or _problem(status))   # never the service's words: a 422 can repeat the question
        return False
    if not _seen_as(out, str(offer.get("email") or "").strip().lower(), tenant_id):
        st.warning(SIGN_IN)                  # the service answered for someone else: nothing of it is shown
        return False
    sections = []
    for s in _list(out.get("sections")):
        if isinstance(s, dict):
            sections.append({"title": str(s.get("title") or ""), "answer": str(s.get("answer") or ""),
                             "citations": [c for c in _list(s.get("citations")) if isinstance(c, dict)]})
    chips = []
    for c in _list(out.get("chips")):
        desk = _word(c.get("desk")) if isinstance(c, dict) else None
        if desk in ROUTED_CHIPS and desk not in chips:
            chips.append(desk)
    offered = out.get("case_offer") if isinstance(out.get("case_offer"), dict) else {}
    kind = _word(offered.get("case_type"))
    case = out.get("case") if isinstance(out.get("case"), dict) else {}
    ss.desk_routed = {"route": _word(out.get("route")), "answer": str(out.get("answer") or ""),
                      "note": str(out.get("note") or ""), "sections": sections, "chips": chips,
                      "kind": kind if kind in CASE_TYPES else None,
                      "drafted": case.get("status") == "draft" and bool(_case_path(case.get("case_id")))}
    if kind == "posh" and "posh" in offered_types(offer):
        ss["desk_kind"] = "posh"             # the POSH card at once: Raise a case draws its chooser after this
    elif ss.desk_routed["drafted"]:
        ss.desk_draft = {"view": case, "token": secrets.token_urlsafe(16)}
    return True


def _section(s: dict) -> None:
    """A desk's answer, as the Chat page shows a reply with citations; plainly when they cannot be drawn."""
    try:
        cited = [_as_source(c) for c in s["citations"]]
    except Exception:  # noqa: BLE001 - a citation the page cannot read is left out, never shown as a traceback
        cited = []
    if cited:
        try:
            render_with_citations(html.escape(s["answer"], quote=False), cited)
            return
        except Exception:  # noqa: BLE001 - shown plainly instead
            pass
    st.markdown(_md(s["answer"]))


def routed_reply(r: dict, offer: dict, tenant_id: str) -> None:
    """The last reply: the note, each desk's section (its citations, and the statute desk's in-force lines inside its
    text), or the code's own reply; then the chips it offers and the case it points to."""
    ss = st.session_state
    with st.container(border=True):
        if r.get("note"):
            st.caption(_md(r["note"]))
        sections = r.get("sections") or []
        for s in sections:
            if len(sections) > 1:
                st.markdown(f"**{_md(s['title'])}**")
            _section(s)
        if not sections:
            st.markdown(_md(r.get("answer")))
        if sections:
            st.caption("DocuMind's answer from your company's documents and the law it holds. If you need a person, "
                       "raise a case.")
        kind, types = r.get("kind"), offered_types(offer)
        if r.get("route") == "case" and kind and kind not in types:
            st.caption("Your company has not set up this kind of case here yet. Please contact the People team "
                       "directly.")
        elif r.get("route") == "case" and kind in START and not r.get("drafted"):
            if st.button(START[kind], key="desk_routed_start"):
                ss["desk_kind"] = kind       # before Raise a case draws its chooser
        for desk in r.get("chips") or []:
            if st.button(ROUTED_CHIPS[desk], key=f"desk_chip_{desk}"):
                if desk == "case" and not sections:
                    # a reply DocuMind did not keep (no search ran): the case starts here, with nothing typed in it
                    if "people_query" in types:
                        ss["desk_kind"] = "people_query"
                elif _ask({"chip": desk}, offer, tenant_id):
                    st.rerun()


# ---------------------------------------------------------------- the page
def desk_page(user):
    email = str(user.get("email") or "").strip().lower()
    try:
        tenant_id, checked = tenant_for(user["email"]), True
    except Exception:  # noqa: BLE001 - the roster could not be read: a plain line, never a traceback
        tenant_id, checked = None, False
    if not tenant_id:
        st.error("Your account is not a member of any DocuMind tenant. Ask an administrator to add you." if checked
                 else "Your account could not be checked just now. Please try again in a minute.")
        st.stop()
    ss = st.session_state
    if "desk_session" not in ss:
        ss.desk_session = uuid.uuid4().hex[:12]  # the Desk's own conversation, apart from the Chat page's
    st.title("DocuMind Desk")
    st.caption("Get help from a person at your company: the team your company or the law names for it.")
    flash = ss.pop("desk_flash", None)
    if flash:
        (st.success if flash[0] == "ok" else st.error)(flash[1])
    if not CHAT_URL:
        st.subheader("Raise a case")
        st.info("Raising a case needs the DocuMind chat service, and it is not set up here. "
                "Please contact the People team directly.")
        return
    s_offer, offer = _api("GET", "/v1/cases/offer")
    s_cases, got = _api("GET", "/v1/cases")
    offer = offer if s_offer == 200 and isinstance(offer, dict) else None
    got = got if s_cases == 200 and isinstance(got, dict) else None
    answered = [b for b in (offer, got) if b is not None]
    if any(not _seen_as(b, email, tenant_id) for b in answered):
        st.warning(SIGN_IN)                  # the service saw someone else: no case of theirs is drawn here
        return
    why = _problem(503 if s_offer == 200 else s_offer, "offer")   # why there is no offer (a 200 it could not read)
    if not answered:
        st.subheader("Raise a case")
        st.info(why)
        return
    if got is None or UNREAD in _roles(got) or UNREAD in _roles(offer):
        raise_section(offer, why)            # the roles could not be read: the case desk only (shared/roles.py)
        st.caption("Your cases could not be loaded just now. Please try again in a minute.")
        return
    roles, types = _roles(got), offered_types(offer)
    employee = offer is not None and EMPLOYEE in _roles(offer)
    if employee and offer.get("desk_route") in ROUTED_MODES:
        routed_half(tenant_id, offer)        # in place of Tell the Desk, and before Raise a case (workshop lesson 10.4)
    elif employee and offer.get("desk_gate") in ("rules", "on"):
        tell_section(types)
        reply_section(types)
    raise_section(offer, why)
    mine_section(got.get("mine"))
    if has_queue_role(roles):
        inbox_section(got.get("inbox"), email, roles, tenant_id, _word(got.get("casework")))
    if got.get("more") is True:
        st.caption("Only the latest cases are shown here. Some older ones are not.")
    if GRC in roles:
        rulings_section(email, tenant_id)          # a legal reviewer's own list: the payroll queue is not theirs
