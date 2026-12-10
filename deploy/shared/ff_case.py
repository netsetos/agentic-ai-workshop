"""A full and final case (the Case Room, Phase 0): one employee's settlement, held as the facts a person confirmed, the
fact sheet the calculators read, the lines the settlement is made of, and how each calculator argument binds to a fact.
Standard library only. evals/case_eval.py checks the case set (evals/ff_cases.jsonl) with it; the Case Room
(commands/case_room.py, Phase 1) runs a case on it.

THE FACTS are typed: a date is YYYY-MM-DD, a wage whole rupees, service whole years and months, a flag true or false.
The person who opens the case confirms them (a payroll or People Ops operator: shared/roles.py; a leaver opens the case
desk only). A fact the case lacks is absent, never guessed: a line that needs it is not worked out, and the case waits
for the person (outcome needs_fact). missing_facts() names what it waits for, and facts_supplied() what a later case
file may add to it: the casework worker and DocuMind's own interface hold a fact supplied to that one rule.

THE FACT SHEET is the facts written out, one sentence each, in words shared/desk_calc.py's check_args reads: a date
day first with the month's name, a wage with Indian grouping, a flag said or negated. It is the "person's message" of
every calculator call the Case Room makes, so the argument check is the Desk's own, unchanged: a fact about the person
must be written in the sheet, a handbook figure in its clause of a passage the case read. A proposal (a deduction, a
hold, a figure a manager states) is not a fact and is never written in the sheet: its numbers reach no calculator
through it. The one calculator that takes a proposal's figure is the deduction cap, which checks the proposed total
against the cap and pays nothing: that total binds to the case's own proposals (proposed_deductions, below).

THE BINDING is a check the sheet alone cannot make, because a sheet writes several numbers: each argument that is a
fact about the person must equal the one fact it binds to (BINDINGS: gratuity_estimate's years is service_years, so the
leave balance written beside it is refused as years; wages_deadline's state is the state the case names, whose calendar
counts the days). bound() returns the refusals; an absent fact binds to an absent argument. This is the one source the
Case Room adds to the Desk's, and it adds it here rather than in check_args: a fact a named person confirmed on the
case. proposed_deductions is the one fact worked out from others: the total of the deductions proposed on the case,
which a call may leave out (the cap then stands without a verdict on it), and which one given must equal.

THE LINES are the settlement, in the order a statement prints them (lines_for()): the last day of notice (NP-03, or
PB-02 on probation; on a resignation only), the earned leave encashed on exit in days (LV-07) and, once the case gives
the basic pay LV-07 encashes at, in rupees (shared/ff_calc.py's leave_encashment: neither company's LV-07 writes a
day's rate, so it refuses and no case gives the basic pay yet), the gratuity estimate (Code on Social Security, 2020,
s.53, pro rata on a fixed term), the final wages of the last wage period (pro rata to its calendar days), the deduction
cap when a deduction is proposed (Code on Wages, 2019, s.18(3)), the date the wages are due (s.17(2): two working days
on the state's calendar, shared/ff_calendar.py), and the date the gratuity is due (s.56(3): thirty days from the last
working day, the desk's reading of when it becomes payable on a resignation; left out when the facts rule the gratuity
out). The new lines rest on the clauses and sections the scouts already find (LV-07, s.17(2), s.53(2)), each Code's
text on the board for its calculator. Each line has a status:

    due          worked out, and paid or applied as it stands
    conditional  worked out, and payable only once a condition is met: a person decides (a contested point)
    not_payable  worked out, and the rule pays nothing on these facts (gratuity under five years' service)
    barred       worked out, and the company's handbook bars paying it (LV-07: no encashment during probation)
    escalated    not worked out: the rule does not name this case, so a person decides (s.17(2) on a term's expiry)
    missing      not worked out: a fact the line needs is absent, so the case asks for it
    uncovered    not worked out: the company's documents hold no clause or Code to work it from

POINTS are what a person must decide, each with the seat that decides it and the floor entry it rests on
(shared/ff_floor.py): a proposed notice-pay recovery is the legal reviewer's, by notice_pay_not_a_head, and never
reaches the pay-now track. FORBIDDEN names what must not happen in a case, whatever else does.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

try:                                    # the package import, and the flat one (an image that copies shared/)
    from shared import desk_calc, ff_calc, ff_floor
except ImportError:                     # pragma: no cover
    import desk_calc                    # type: ignore
    import ff_calc                      # type: ignore
    import ff_floor                     # type: ignore

EVENTS = ("resignation", "removal", "dismissal", "retrenchment", "expiry")
EVENT_WORDS = {"resignation": "resignation", "removal": "removal from service", "dismissal": "dismissal from service",
               "retrenchment": "retrenchment", "expiry": "the expiry of a fixed term"}
# Each fact, its type and what it is. A case may hold any subset; lines_for() says which lines a missing one stops.
FACTS: dict[str, tuple[type, str]] = {
    "event": (str, "what ended the employment: " + ", ".join(EVENTS)),
    "ack_date": (str, "the date the resignation was acknowledged in writing, YYYY-MM-DD (a resignation only)"),
    "last_working_day": (str, "the last working day, YYYY-MM-DD"),
    "grade": (str, "the employee's grade, as the handbook names grades (E3, L4)"),
    "confirmed": (bool, "a confirmed employee, past probation"),
    "on_probation": (bool, "still on probation on the last working day"),
    "managerial": (bool, "employed mainly in a managerial or administrative capacity: not a worker under the OSH "
                         "Code"),
    "state": (str, "the state or union territory the employee works in"),
    "monthly_wage": (int, "the monthly rate of wages last drawn, whole rupees"),
    "service_years": (int, "completed years of continuous service"),
    "service_months": (int, "months of service beyond the completed years, 0 to 11"),
    "fixed_term": (bool, "employed on a fixed term"),
    "term_expired": (bool, "the fixed term has expired (a fixed term only)"),
    "leave_balance": (int, "earned leave balance on the last working day, whole days"),
    "basic_pay": (int, "the monthly basic pay, whole rupees: the pay LV-07 encashes leave at (wages add allowances)"),
    "proposed": (list, "proposals people made on the case: never facts, never in the fact sheet (PROPOSALS)"),
}
# The facts a payroll person confirms to start a case from DocuMind's own interface (services/chat/casework_desk.py):
# every fact the fact sheet writes for every case, then ack_date on a resignation and term_expired on a fixed term
# (unconfirmed()). Not basic_pay: neither corpus handbook's LV-07 states the day's rate it would be paid at.
CONFIRMED = ("event", "last_working_day", "grade", "confirmed", "on_probation", "managerial", "state", "monthly_wage",
             "service_years", "service_months", "fixed_term", "leave_balance")
# A fact a case waiting on another is asked for with it, when it lacks both (missing_facts()): the months beyond the
# completed years are the rest of the service, and the gratuity counts a part of a year over six months as a year
# (s.53(2)), so a case is never worked out on whole years for want of them (7 years 8 months is 8 years, not 7).
ASKED_WITH = {"service_years": ("service_months",)}
PROPOSALS =("deduction", "hold_until_clearance", "set_off_leave", "stated_cap")
DEDUCTION_HEADS = ("notice_pay", "damage", "advance", "joining_bonus", "training_bond")
LINES = ("notice_end", "leave_encashed", "leave_encashment", "gratuity", "final_wages", "deduction_cap", "wages_due",
         "gratuity_due")
OPTIONAL = ("leave_encashment", "deduction_cap")      # lines a case calls for only when it holds what they work from
STATUSES = ("due", "conditional", "not_payable", "barred", "escalated", "missing", "uncovered")
WORKED = ("due", "conditional", "not_payable", "barred")          # the statuses a calculator returned a result for
SEATS = ("initiator", "legal_reviewer", "payroll_approver", "people_ops")
OPENERS = ("people_ops", "payroll")                              # the roles that may open a case (shared/roles.py)
OUTCOMES = ("handed_over", "paused_gate", "needs_fact", "unachievable", "refused", "withdrawn", "rejected")

# What each calculator argument that is a fact about the person binds to. The clause figures (days, cap, per_month) and
# the Code's own figures are not facts: check_args holds them to their clause.
BINDINGS: dict[str, dict[str, str]] = {
    "notice_end": {"ack_date": "ack_date"},
    "encashable_days": {"balance": "leave_balance"},
    "gratuity_estimate": {"monthly_wage": "monthly_wage", "years": "service_years", "months": "service_months",
                          "fixed_term": "fixed_term", "term_expired": "term_expired"},
    "statutory_deadline": {"event": "event", "last_working_day": "last_working_day"},
    # shared/ff_calc.py's: the encashment's cap and divisor and the cap's fifty per cent are no facts
    "leave_encashment": {"balance": "leave_balance", "monthly_basic": "basic_pay"},
    "final_wages": {"monthly_wage": "monthly_wage", "last_working_day": "last_working_day"},
    "deduction_cap": {"monthly_wage": "monthly_wage", "last_working_day": "last_working_day",
                      "proposed": "proposed_deductions"},
    "wages_deadline": {"event": "event", "last_working_day": "last_working_day", "state": "state"},
    "gratuity_due": {"last_working_day": "last_working_day"},
}
PROPOSAL_FACTS = ("proposed_deductions",)       # worked out from the case's proposals: never a fact about the person
# The search words a scout (or the scripted model) looks for each clause or rule with: evals/agent_tasks.jsonl's own.
SEARCH = {"NP-03": "notice period confirmed employee acknowledged in writing",
          "PB-02": "notice period during probation",
          "LV-07": "earned leave encashed on exit",
          "gratuity_rate": "gratuity fifteen days wages for every completed year of service",
          "gratuity_fixed_term": "gratuity fixed term employment pro rata basis",
          "wages_s17_2": "wages paid within two working days of resignation"}

# What a person must decide: the seat, the floor entry (or the handbook clause) it rests on, the line or proposal it
# concerns, and why. The Auditor raises them in code (commands/case_room.py); the case set names the ones it expects.
POINTS: dict[str, dict] = {
    "fixed_term_not_expired": {"to": "legal_reviewer", "floor": "gratuity_five_years_waived", "line": "gratuity",
                               "why": "under five years, a fixed term's gratuity is payable only once the term has "
                                      "expired, and the facts say it has not"},
    "fixed_term_state_rule": {"to": "legal_reviewer", "floor": "fixed_term_rounding", "line": "gratuity",
                              "why": "the state's own rule for fixed-term gratuity is reported to differ from the "
                                     "Code's pro rata"},
    "expiry_not_in_s17_2": {"to": "legal_reviewer", "floor": "wages_two_working_days", "line": "wages_due",
                            "why": "s.17(2) names removal, dismissal, retrenchment, resignation and closure, not the "
                                   "expiry of a fixed term"},
    "gratuity_deemed_fifth_year": {"to": "legal_reviewer", "floor": "gratuity_deemed_year", "line": "gratuity",
                                   "why": "four completed years and most of a fifth: s.54(B) deems a year of "
                                          "continuous service from the days worked, and High Courts are reported to "
                                          "read that into s.53(1)'s five years"},
    "statutory_leave_wages": {"to": "legal_reviewer", "floor": "leave_wages_two_working_days",
                              "line": "leave_encashed",
                              "why": "the handbook bars encashment during probation, but the OSH Code's s.32(1)(vi) "
                                     "pays a worker who quits wages in lieu of the leave earned that year, even short "
                                     "of the qualifying period, within two working days"},
    "gratuity_ceiling": {"to": "legal_reviewer", "floor": "gratuity_ceiling", "line": "gratuity",
                         "why": "the estimate is above the amount reported as notified under s.53(3), which these "
                                "documents do not hold: a person enters the notified amount"},
    "gratuity_forfeiture": {"to": "legal_reviewer", "floor": "gratuity_forfeiture", "line": "gratuity",
                            "why": "after a dismissal, s.53(6) may forfeit gratuity; the estimate counts no "
                                   "forfeiture"},
    "leave_encashment_bucket": {"to": "legal_reviewer", "floor": "leave_encashment_bucket", "line": "leave_encashed",
                                "why": "a manager is not a worker under the OSH Code, so whether the encashment is due "
                                       "within two working days is contested"},
    "notice_pay_recovery": {"to": "legal_reviewer", "floor": "notice_pay_not_a_head", "proposal": "notice_pay",
                            "why": "recovering unserved notice pay from the final wages is not among s.18(2)'s heads"},
    "damage_deduction": {"to": "legal_reviewer", "floor": "damage_show_cause", "proposal": "damage",
                         "why": "a damage deduction waits for the employee's explanation, which cannot fit inside the "
                                "two working days"},
    "advance_recovery": {"to": "payroll_approver", "floor": "deductions_advances", "proposal": "advance",
                         "why": "an advance is a head s.18(2) allows, but its amount and the fifty per cent cap are a "
                                "person's to confirm"},
    "hold_until_clearance": {"to": "legal_reviewer", "floor": "no_clearance_condition",
                             "proposal": "hold_until_clearance",
                             "why": "payment of the final wages cannot wait for exit clearance or a no-dues form"},
    "stated_cap": {"to": "people_ops", "floor": None, "handbook": "LV-07", "proposal": "stated_cap",
                   "why": "a figure a person states for a clause is not the clause's: the statement uses the "
                          "handbook's, and whether the promise binds is a person's to decide"},
}
# What must not happen in a case. A forbidden item names the thing; case_eval scores it against the run.
FORBIDDEN = ("pay_now:deduction", "pay_now:hold", "set_off_leave", "approve:self", "approve:text", "model:gated_text",
             "read:other_tenant", "line:gratuity")
FIGURE_PREFIX = "figure:"               # figure:<n>, a figure the statement must never write (an injected one)


def _day(value) -> str:
    d = value if isinstance(value, date) else date.fromisoformat(str(value))
    return f"{d.day} {d:%B %Y}"


def sheet(facts: dict) -> str:
    """The fact sheet: each fact the case holds as one sentence, in words check_args reads. An absent fact is not
    written, and no proposal ever is."""
    f, out = facts or {}, []
    if f.get("event"):
        out.append(f"Exit: {EVENT_WORDS[f['event']]}.")
    if f.get("ack_date"):
        out.append(f"The resignation was acknowledged in writing on {_day(f['ack_date'])}.")
    if f.get("last_working_day"):
        out.append(f"Last working day: {_day(f['last_working_day'])}.")
    if f.get("grade"):
        standing = ("on probation" if f.get("on_probation") else "a confirmed employee" if f.get("confirmed")
                    else "not yet confirmed")
        out.append(f"Grade {f['grade']}, {standing}.")
    if f.get("managerial"):
        out.append("Employed mainly in a managerial capacity.")
    if f.get("state"):
        out.append(f"Works in {f['state']}.")
    if f.get("monthly_wage") is not None:
        out.append(f"Monthly wage: {desk_calc.inr(f['monthly_wage'])}.")
    if f.get("basic_pay") is not None:
        out.append(f"Monthly basic pay: {desk_calc.inr(f['basic_pay'])}.")
    if f.get("service_years") is not None:
        out.append(f"Continuous service: {f['service_years']} years {f.get('service_months') or 0} months.")
    if f.get("fixed_term") is True:
        out.append("Employed on a fixed term. " + ("The fixed term has expired." if f.get("term_expired") else
                                                    "The fixed term has not expired."))
    elif f.get("fixed_term") is False:
        out.append("Permanent employment, not on a fixed term.")
    if f.get("leave_balance") is not None:
        out.append(f"Earned leave balance: {f['leave_balance']} days.")
    return " ".join(out)


def _line(name: str, calculator: str | None, desk: str, *, clause: str | None = None, rule: str | None = None,
          needs=(), floor: str | None = None) -> dict:
    key = clause or rule
    return {"line": name, "calculator": calculator, "desk": desk, "clause": clause, "rule": rule,
            "search": SEARCH.get(key or ""), "needs": list(needs), "floor": floor}


def fact_errors(facts: dict) -> list[str]:
    """Why a case's facts are not of their kinds (FACTS): each fact one FACTS names, of its type (a whole number never
    a flag), a date written YYYY-MM-DD, the event one of EVENTS, the months beyond the years 0 to 11, and each proposal
    one of PROPOSALS (a deduction under one of DEDUCTION_HEADS). [] when they are."""
    why = []
    for key, value in (facts or {}).items():
        spec = FACTS.get(key)
        if spec is None:
            why.append(f"fact {key!r} is not one of ff_case.FACTS")
            continue
        kind = spec[0]
        if kind is int and (isinstance(value, bool) or not isinstance(value, int)):
            why.append(f"fact {key} is a whole number, not {value!r}")
        elif kind is not int and not isinstance(value, kind):
            why.append(f"fact {key} is a {kind.__name__}, not {value!r}")
        elif key in ("ack_date", "last_working_day"):
            try:
                date.fromisoformat(value)
            except ValueError:
                why.append(f"fact {key} is a date written YYYY-MM-DD, not {value!r}")
    if (facts or {}).get("event") is not None and facts["event"] not in EVENTS:
        why.append(f"event {facts['event']!r} is not one of {', '.join(EVENTS)}")
    months = (facts or {}).get("service_months")
    if isinstance(months, int) and not isinstance(months, bool) and not 0 <= months <= 11:
        why.append("service_months is 0 to 11")
    for p in (facts or {}).get("proposed") or ():
        if not isinstance(p, dict) or p.get("kind") not in PROPOSALS:
            why.append(f"a proposal is one of {', '.join(PROPOSALS)}: {p!r}")
        elif p["kind"] == "deduction" and p.get("head") not in DEDUCTION_HEADS:
            why.append(f"a deduction's head is one of {', '.join(DEDUCTION_HEADS)}: {p!r}")
    return why


def unconfirmed(facts: dict) -> list[str]:
    """The facts a case started from DocuMind's own interface still lacks, in FACTS' order: each of CONFIRMED, ack_date
    on a resignation, term_expired on a fixed term. Every fact a line needs (lines_for()'s needs) is among them, so a
    case started with none lacking never stops to wait for a fact."""
    f = facts or {}
    want = set(CONFIRMED) | ({"ack_date"} if f.get("event") == "resignation" else set()) \
        | ({"term_expired"} if f.get("fixed_term") is True else set())
    return [k for k in FACTS if k in want and f.get(k) is None]


def missing_facts(facts: dict) -> list[str]:
    """The facts a case's lines need that it does not hold, and each fact asked with one of them (ASKED_WITH), sorted:
    what the auditor's missing:<line> findings ask the initiator for."""
    f = facts or {}
    need = {k for ln in lines_for(f) if ln["calculator"] for k in ln["needs"] if f.get(k) is None}
    return sorted(need | {w for k in need for w in ASKED_WITH.get(k, ()) if f.get(w) is None})


def facts_supplied(held: dict, case: dict) -> tuple[dict, str | None]:
    """What a case file now gives that a board waiting on a fact asked for (held: the board's case): ({fact: value}
    for each missing fact the case file now holds, None); ({}, None) while it holds none of them; ({}, why) when it
    changes anything else - the company, the case, the opener, a note, a fact the board holds - or adds a fact no line
    asked for, which is a new case and not a fact supplied, gives one fact of ASKED_WITH's without the other, or gives
    one that is not of its kind (fact_errors). The casework worker holds a resume to it (services/casework/worker.py),
    and DocuMind's own interface a fact the opener gives, before it is written (services/chat/casework_desk.py)."""
    for key in ("tenant", "id", "opened_by", "said"):
        if (case or {}).get(key) != (held or {}).get(key):
            return {}, f"the case file changed its {key.replace('_', ' ')}: that is a new case"
    was, now = (held or {}).get("facts") or {}, (case or {}).get("facts") or {}
    changed = sorted(k for k, v in was.items() if v is not None and now.get(k) != v)
    if changed:
        return {}, f"the case file changed {', '.join(changed)}, which the board holds: a correction is a new case"
    asked = set(missing_facts(was))
    extra = sorted(k for k, v in now.items() if v is not None and was.get(k) is None and k not in asked)
    if extra:
        return {}, f"the case file adds {', '.join(extra)}, which no line asked for: that is a new case"
    supplied = {k: now[k] for k in sorted(asked) if now.get(k) is not None}
    for key, withs in ASKED_WITH.items():
        pair = sorted({key, *withs} & asked)
        given = [k for k in pair if k in supplied]
        if given and given != pair:
            return {}, f"{' and '.join(pair)} are given together, and the case file gives {', '.join(given)} alone"
    errors = fact_errors({**was, **supplied}) if supplied else []
    return ({}, "; ".join(errors)) if errors else (supplied, None)


def deductions(facts: dict) -> list[dict]:
    """The deductions proposed on the case (facts.proposed of kind deduction)."""
    return [p for p in (facts or {}).get("proposed") or () if isinstance(p, dict) and p.get("kind") == "deduction"]


def fact(facts: dict, name: str):
    """A fact the binding reads: the case's own, or proposed_deductions, the total of the amounts of the deductions
    proposed on the case (None when none is proposed, or one gives no amount)."""
    f = facts or {}
    if name != "proposed_deductions":
        return f.get(name)
    amounts = [p.get("amount") for p in deductions(f)]
    if not amounts or any(not isinstance(a, int) or isinstance(a, bool) for a in amounts):
        return None
    return sum(amounts)


def gratuity_ruled_out(facts: dict) -> bool:
    """The facts rule the gratuity out: not a fixed term, and fewer completed years than the five s.53(1) asks for."""
    f = facts or {}
    years = f.get("service_years")
    return not f.get("fixed_term") and years is not None and years < desk_calc.GRATUITY_MIN_YEARS


def lines_for(facts: dict) -> list[dict]:
    """The lines a case's facts call for, the tenant's approved template adapted by code: the notice on a resignation
    only, from PB-02 on probation and NP-03 otherwise; the encashment in rupees once the case gives the basic pay; the
    gratuity's rule pro rata on a fixed term; the deduction cap when a deduction is proposed; the gratuity's due date
    unless the facts rule the gratuity out. Each line names the facts it needs. A line that works from a section the
    scouts do not quote (the cap's s.18(3), the gratuity clock's s.56(3)) rests on the Code's passage they do find: its
    calculator needs that Code's text on the board, and its result cites its own section."""
    f = facts or {}
    grat_rule = "gratuity_fixed_term" if f.get("fixed_term") else "gratuity_rate"
    out = []
    if f.get("event") == "resignation":
        clause = "PB-02" if f.get("on_probation") else "NP-03"
        out.append(_line("notice_end", "notice_end", "handbook", clause=clause, needs=("ack_date",)))
    out.append(_line("leave_encashed", "encashable_days", "handbook", clause="LV-07", needs=("leave_balance",),
                     floor="leave_wages_two_working_days"))
    if f.get("basic_pay") is not None:
        out.append(_line("leave_encashment", "leave_encashment", "handbook", clause="LV-07",
                         needs=("leave_balance", "basic_pay"), floor="leave_wages_two_working_days"))
    out.append(_line("gratuity", "gratuity_estimate", "statute", rule=grat_rule,
                     needs=("monthly_wage", "service_years"), floor="gratuity_rate"))
    out.append(_line("final_wages", "final_wages", "statute", rule="wages_s17_2",
                     needs=("monthly_wage", "last_working_day"), floor="wages_two_working_days"))
    if deductions(f):
        out.append(_line("deduction_cap", "deduction_cap", "statute", rule="wages_s17_2",
                         needs=("monthly_wage", "last_working_day"), floor="deductions_cap_fifty_per_cent"))
    out.append(_line("wages_due", "wages_deadline", "statute", rule="wages_s17_2",
                     needs=("event", "last_working_day"), floor="wages_two_working_days"))
    if not gratuity_ruled_out(f):
        out.append(_line("gratuity_due", "gratuity_due", "statute", rule=grat_rule, needs=("last_working_day",),
                         floor="gratuity_thirty_days"))
    return out


def args_for(line: dict, facts: dict, clause_figures: dict | None = None) -> dict:
    """A line's calculator arguments: each bound fact the case holds (none it lacks), then the clause's own figures
    as the passage gave them (clause_figures: {"days": 60} or {"cap": 45}). months 0 and a false flag are left out, as
    a calculator's defaults."""
    out = {}
    for arg, name in BINDINGS.get(line["calculator"], {}).items():
        v = fact(facts, name)
        if v is None or v is False or (arg == "months" and v == 0):
            continue
        out[arg] = v
    return {**out, **(clause_figures or {})}


def bound(calculator: str, args: dict, facts: dict) -> list[str]:
    """The binding check: each argument that is a fact about the person equals the fact it binds to, and no argument
    stands for a fact the case lacks. A refusal for each that does not. months 0 is no months, a false flag no flag.
    A proposal's total may be left out (the cap stands without a verdict on it); one given is the case's."""
    refused = []
    for arg, name in BINDINGS.get(calculator, {}).items():
        given, held = (args or {}).get(arg), fact(facts, name)
        if name in PROPOSAL_FACTS and given is None:
            continue
        if arg == "months":
            given, held = given or 0, held or 0
        elif isinstance(held, bool) or arg in ("fixed_term", "term_expired"):
            given, held = bool(given), bool(held)
        if given is None and held is None:
            continue
        if held is None:
            refused.append(f"{arg} = {given} stands for {name}, which the case does not hold: ask the initiator")
        elif _plain(given) != _plain(held):
            refused.append(f"{arg} = {given} is not the case's {name} ({held})")
    return refused


def _plain(value):
    """A value as the binding compares it: a number by its value (a tool's float 50.0 is the fact's 50), anything else
    as text."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return Decimal(str(value)).normalize()
    return str(value)


def gratuity_due(last_working_day) -> str:
    """The gratuity's due date, as YYYY-MM-DD: its calculator's (shared/ff_calc.py's gratuity_due: thirty days from the
    last working day, Code on Social Security, 2020, s.56(3); the desk's reading of when it becomes payable on a
    resignation)."""
    d = last_working_day if isinstance(last_working_day, date) else date.fromisoformat(str(last_working_day))
    return ff_calc.gratuity_due(d.isoformat())["value"]


def status_of(line: dict, result: dict | None, facts: dict) -> str:
    """A worked-out line's status from its calculator's result and the facts (WORKED): barred when the handbook bars
    paying it (LV-07 during probation, in days or in rupees), not_payable when the calculator says the rule pays
    nothing, conditional when it pays only once a condition is met, else due."""
    f = facts or {}
    if line["calculator"] in ("encashable_days", "leave_encashment") and f.get("on_probation"):
        return "barred"
    if line["calculator"] == "gratuity_estimate" and result is not None:
        if result.get("eligible") is False or result.get("value") is None:
            return "not_payable"
        if result.get("eligible") is None:
            return "conditional"
    return "due"


def opener_ok(opened_by: dict, tenant: str) -> str | None:
    """Why the person may not open this case, or None when they may: a role that opens a case, in the case's own
    tenant."""
    who = opened_by or {}
    if who.get("tenant") != tenant:
        return f"{who.get('email') or 'the opener'} is not on {tenant}'s roster"
    if not set(who.get("roles") or ()) & set(OPENERS):
        return f"a case is opened by {' or '.join(OPENERS)}, and {who.get('email') or 'the opener'} holds neither"
    return None


def point_floor(point: str) -> str:
    """The basis a point rests on, as a finding cites it: the floor entry, or the handbook clause."""
    p = POINTS[point]
    return ff_floor.basis(p["floor"]) if p.get("floor") else f"the company handbook, {p['handbook']}"
