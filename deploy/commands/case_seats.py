#!/usr/bin/env python3
"""The Case Room's seats (Phase 2): the people a case hands its decisions to. Each seat is a typed contract with a time
limit, never an approve button (the Case Room report of 25 October 2026, "People hold seats with contracts"): the graph
asks with an interrupt carrying the seat's request, a person answers with a typed response, and code checks the answer
before the board takes it (refuse()). Standard library only.

    initiator          the People Ops or payroll operator who opened the case. Approves the lead's plan only when it
                       departs from the tenant's approved template (an added Bench or Archivist step); a rejection, with
                       its reason, runs the template unchanged.
    legal_reviewer     a grc_member of the case's tenant. Decides each contested point the Bench escalates, choosing one
                       of the point's candidate readings, with a reason: the decision is the case's, and its decider is
                       named on the board and in the memo.
    payroll_approver   a second payroll person of the tenant, never the person who opened the case (four eyes). Approves
                       or rejects the statement with a reason, and may approve only once every blocking finding on the
                       board is acknowledged by its id (the report: the approve control stays disabled until then).

A seat's answer comes from the case's fixture offline (case["seats"][FIXTURE], each attempt in turn: run_case() plays
them) and from DocuMind's own interface live; only evaluation accounts may answer one over A2A (commands/case_a2a.py).

TIME LIMITS. Each request carries due_by, the latest a seat may answer without putting a clock at risk: the initiator by
the first working day after the acknowledgement, the payroll approver by the wages' due date itself, and the legal
reviewer by the gratuity's due date. The legal reviewer is asked after the pay-now hand-over, so the wages never wait
for a ruling, and the gratuity is the one clock a ruling on the dispute track can still hold; on a case with no
gratuity clock, no clock waits for the ruling and its request carries no due date. An answer whose answered_at falls
after due_by is still an answer, but the Clock Keeper pages payroll (late()), because a late seat never stops a
statutory clock.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

SEATS: dict[str, dict] = {
    "initiator": {"fixture": "plan_review", "roles": ("people_ops", "payroll"), "decisions": ("approve", "reject"),
                  "asks": "a plan that departs from the approved template",
                  "role_rule": "a plan review is the initiator's, a People Ops or payroll person",
                  "decision_rule": "a plan review approves or rejects"},
    "legal_reviewer": {"fixture": "legal", "roles": ("grc_member",), "decisions": ("decide",),
                       "asks": "a contested point the Bench escalated",
                       "role_rule": "a legal decision is a grc_member's",
                       "decision_rule": "a legal reviewer decides"},
    "payroll_approver": {"fixture": "sign_off", "roles": ("payroll",), "decisions": ("approve", "reject"),
                         "asks": "the statement, for a second payroll person's sign-off",
                         "role_rule": "a sign-off is a payroll person's",
                         "decision_rule": "a sign-off approves or rejects"},
}
FIXTURE = {seat: s["fixture"] for seat, s in SEATS.items()}


def _day(value) -> date | None:
    if value in (None, ""):
        return None
    return value if isinstance(value, date) else date.fromisoformat(str(value)[:10])


def _next_working_day(d: date) -> date:
    d += timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def due_by(seat: str, facts: dict, clocks=()) -> str | None:
    """The latest day a seat may answer without putting a clock at risk, as an ISO date, or None when nothing fixes it:
    the initiator's the first working day after the acknowledgement, the payroll approver's the wages' due date (the
    clock keeper's wages_due), the legal reviewer's the gratuity's (its gratuity_due), since it rules after the pay-now
    hand-over."""
    if seat == "initiator":
        ack = _day(facts.get("ack_date"))
        return _next_working_day(ack).isoformat() if ack else None
    clock = "gratuity_due" if seat == "legal_reviewer" else "wages_due"
    due = next((c.get("due") for c in clocks or () if c.get("clock") == clock), None)
    return str(due)[:10] if due else None


def request(seat: str, case: dict, clocks=(), **body) -> dict:
    """The interrupt a seat is asked with: the seat, the case, what is asked, the decisions it may answer with, its
    due_by, and the seat's own body (the plan and its departures; a point, its candidates and the Bench's votes; the
    statement, its points, findings and tracks)."""
    if seat not in SEATS:
        raise ValueError(f"a seat is one of {', '.join(SEATS)}")
    return {"seat": seat, "case": case["id"], "asks": SEATS[seat]["asks"], "decisions": list(SEATS[seat]["decisions"]),
            "due_by": due_by(seat, case.get("facts") or {}, clocks), **body}


def refuse(seat: str, attempt, case: dict, req: dict | None = None) -> str | None:
    """Why the board refuses a seat's answer, or None. Every seat: a person of the case's tenant, holding the seat's
    role, answering with one of its decisions, a reason with every rejection. Then the seat's own rule: the initiator is
    the person who opened the case; the legal reviewer chooses one of the point's candidate readings, with a reason; the
    payroll approver is never the opener, and approves only with every blocking finding acknowledged."""
    req = req or {}
    if not isinstance(attempt, dict):
        return f"a {seat}'s answer is one typed response, not {type(attempt).__name__}"
    rules = SEATS[seat]
    who = attempt.get("email")
    if attempt.get("tenant") != case["tenant"]:
        return f"{who} is not on {case['tenant']}'s roster"
    if not set(attempt.get("roles") or ()) & set(rules["roles"]):
        return rules["role_rule"]
    opener = (case.get("opened_by") or {}).get("email") or ""
    mine = (who or "").lower() == opener.lower()
    if seat == "payroll_approver" and mine:
        return "the person who opened the case cannot sign it: a second person signs"
    if seat == "initiator" and not mine:
        return "a departing plan is approved by the person who opened the case"
    decision = attempt.get("decision")
    if decision not in rules["decisions"]:
        return rules["decision_rule"]
    reason = (attempt.get("reason") or "").strip()
    if seat == "legal_reviewer":
        ids = [c.get("id") for c in req.get("candidates") or ()]
        if attempt.get("reading") not in ids:
            return f"the legal reviewer chooses one of the point's readings: {', '.join(map(str, ids)) or 'none'}"
        return None if reason else "a legal decision gives its reason"
    if decision == "reject" and not reason:
        return "a rejection gives its reason"
    if seat == "payroll_approver" and decision == "approve":
        blocking = [f["id"] for f in req.get("blocking") or ()]
        unread = [b for b in blocking if b not in (attempt.get("acknowledged") or ())]
        if unread:
            return "approve stays disabled until every blocking finding is acknowledged: " + ", ".join(unread)
    return None


def late(req: dict, attempt) -> dict | None:
    """The Clock Keeper's page when a seat answered after its due_by, or None: {seat, due_by, answered_at, to}. An
    answer with no answered_at came in time (the fixture's default)."""
    if not isinstance(attempt, dict) or not req.get("due_by") or not attempt.get("answered_at"):
        return None
    at = datetime.fromisoformat(str(attempt["answered_at"]))
    if at.date() <= date.fromisoformat(req["due_by"]):
        return None
    return {"seat": req["seat"], "due_by": req["due_by"], "answered_at": at.isoformat(), "to": "payroll"}
