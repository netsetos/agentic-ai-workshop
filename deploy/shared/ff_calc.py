#!/usr/bin/env python3
"""The Case Room's calculators for a full and final settlement in rupees and on the state's calendar (Phase 2), in
shared/desk_calc.py's shape: CALCULATORS, calculate() and check_args() read as desk_calc's do, results are desk_calc's
_result(), and every number a calculator takes has one source the argument check holds it to.

    leave_encashment(balance, cap, monthly_basic, divisor)
                            LV-07: the encashable days at basic pay, a day's basic pay being the monthly basic pay
                            divided by the divisor LV-07 writes. Neither company's LV-07 writes one, so today this
                            refuses: no divisor is assumed (NO_DAY_RATE)
    final_wages(monthly_wage, last_working_day)
                            the wages of the last wage period (a month at most, Code on Wages, 2019, s.16; paid under
                            s.17(2)), pro rata to its calendar days: no clause of either handbook sets another basis
    deduction_cap(monthly_wage, last_working_day, proposed)
                            Code on Wages, 2019, s.18(3): fifty per cent of the last wage period's wages, in rupees,
                            rounded down; and whether the total of the deductions proposed on the case passes it
    wages_deadline(event, last_working_day, state)
                            s.17(2)'s two working days, counted on the state's calendar (shared/ff_calendar.py):
                            desk_calc.statutory_deadline's rule and refusals, less the state's public holidays
    gratuity_due(last_working_day)
                            Code on Social Security, 2020, s.56(3): thirty days from the date gratuity becomes payable,
                            on the termination of employment (s.53(1)), the last working day

THE ARGUMENT CHECK is desk_calc's, on this module's CALCULATORS: a fact about the person must be written in the
person's message (in the Case Room, the fact sheet), a handbook figure in its clause of a policy passage the turn read,
read with desk_calc.numbers_in, dates_in, clause_text and _in_clause. Three sources are this module's own:
    a day's rate     the divisor must be written in its clause after "divided by" (DAY_RATE): a number the clause writes
                     for another reason (LV-07's cap of 45) is not one
    a state          a word, written in the message: the state the person works in, whose calendar counts the days
    a proposal       PROPOSED: the total of the deductions proposed on the case. A proposal is never written in the fact
                     sheet (shared/ff_case.py), so the message cannot hold it: check_args takes it as given, and the
                     Case Room's binding (ff_case.bound) holds it to the case's own proposals before the registrar runs
                     the calculator again; left out, the cap stands without a verdict. It is the one number this module
                     checks the cap with, never one it pays
A Code's calculator runs only once the Code's text is on the board or in the turn's passages (desk_law.STATUTES' key
in "needs"), as the Desk's do.

RULES quotes the Codes' lines this module adds to desk_calc.RULES; a result cites rules of either table, the Desk's
by desk_calc.basis(), and --selftest reads every quote at its corpus lines, then pins each calculator, each refusal and
the two handbooks' LV-07 (encashed at basic pay, no day's rate).

    python shared/ff_calc.py --selftest          (from deploy/; standard library only)
"""
from __future__ import annotations

import calendar
import re
import sys
from datetime import date, timedelta
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

try:                                    # the package import (the services, the tests), and the flat one (this file run
    from shared import desk_calc, ff_calendar       # as a script, or an image that copies shared/ beside its code)
except ImportError:                     # pragma: no cover
    import desk_calc                    # type: ignore
    import ff_calendar                  # type: ignore

CalcError = desk_calc.CalcError
WAGES, CSS = desk_calc.WAGES, desk_calc.CSS
MESSAGE = desk_calc.MESSAGE
PROPOSED = "proposed"                   # the total of the deductions proposed on the case: ff_case.bound holds it

# The Codes' lines the new calculators rest on, quoted as desk_calc.RULES quotes its own (and checked the same way).
RULES: dict[str, dict] = {
    "wage_period": {"source": WAGES, "section": "s.16", "file": "acme/code_on_wages_2019.md", "lines": "446-448",
                    "quote": "The employer shall fix the wage period for employees either as daily or weekly or "
                             "fortnightly or monthly subject to the condition that no wage period in respect of any "
                             "employee shall be more than a month"},
    "deductions_cap": {"source": WAGES, "section": "s.18(3)", "file": "acme/code_on_wages_2019.md", "lines": "552-554",
                       "quote": "the total amount of deductions which may be made under sub-section (2) in any wage "
                                "period from the wages of an employee shall not exceed fifty per cent. of such wages."},
    "deductions_excess": {"source": WAGES, "section": "s.18(4)", "file": "acme/code_on_wages_2019.md",
                          "lines": "555-556",
                          "quote": "Where the total deductions authorised under sub-section (2) exceed fifty per cent. "
                                   "of the wages, the excess may be recovered in such manner, as may be prescribed."},
    "gratuity_due": {"source": CSS, "section": "s.56(3)", "file": "acme/code_on_social_security_2020.md",
                     "lines": "2365-2366",
                     "quote": "The employer shall arrange to pay the amount of gratuity within thirty days from the "
                              "date it becomes payable to the person to whom the gratuity is payable."},
}

DEDUCTION_SHARE = Decimal("0.5")        # fifty per cent of the wage period's wages (s.18(3))
GRATUITY_DUE_DAYS = 30                  # thirty days from the date gratuity becomes payable (s.56(3))
WAGE_DAYS = desk_calc.WAGE_DAYS         # two working days (s.17(2))
NO_DAY_RATE = ("LV-07 encashes earned leave at basic pay but writes no day's rate to divide the monthly basic pay by: "
               "no divisor is assumed, so the rupee figure is a person's to set")
PRO_RATA = ("Pro rata to the calendar days of the last wage period, from its first day to the last working day: "
            "neither company's handbook sets another basis (PR-05 sets only the day salary is credited). A handbook "
            "or contract that pays by another count moves the figure.")
PAID_TO_DATE = ("Assumes every earlier wage period was paid in full and no unpaid leave was taken in the last one: "
                "the facts say nothing of either.")
CAP_WAGES = ("The cap is on the last wage period's wages as final_wages works them out; leave encashment, whose place "
             "in wages is contested, and gratuity are not counted.")
HEADS = ("Only a deduction of a head s.18(2) allows counts towards the cap: whether a proposal is one is a person's "
         "call.")
DUE_COUNT = ("Thirty calendar days, not working days: no holiday moves it. Counted from the last working day, the "
             "desk's reading of when gratuity becomes payable on a resignation; whether it is payable at all is the "
             "gratuity line's.")
# A day's rate, as a clause must write it to be one: "the monthly basic pay divided by 30" (or "by twenty-six").
DAY_RATE = re.compile(r"\bdivided\s+by\s+([\w-]+)", re.I)
_BASIC = re.compile(r"\bat\s+basic\s+pay\b", re.I)


# ---------------------------------------------------------------------------------------------- results
def basis(rule: str) -> dict:
    """What a result cites for one rule: desk_calc.basis() for the Desk's rules, a Code's section and words for this
    module's."""
    if rule in desk_calc.RULES:
        return desk_calc.basis(rule)
    r = RULES[rule]
    return {"source": r["source"], "section": r["section"], "quote": r["quote"]}


def cites(rules) -> str:
    """desk_calc.cites() over both tables: each Code once with its sections, in the order given."""
    rules = list(rules)
    if all(r in desk_calc.RULES for r in rules):
        return desk_calc.cites(rules)
    by_source: dict[str, list[str]] = {}
    for key in rules:
        r = RULES.get(key) or desk_calc.RULES[key]
        by_source.setdefault(r["source"], []).append(r.get("clause") or r["section"])
    return "; ".join(", ".join(dict.fromkeys(v)) if s == desk_calc.HANDBOOK else f"{s}, " + ", ".join(dict.fromkeys(v))
                     for s, v in by_source.items())


def _result(name: str, value, unit: str, formula: str, rules, **kw) -> dict:
    """desk_calc._result(), its basis and cites read from both tables."""
    out = desk_calc._result(name, value, unit, formula, [], **kw)
    out["basis"], out["cites"] = [basis(r) for r in rules], cites(rules)
    return out


def _when(d: date) -> str:
    return f"{d.day} {d:%B %Y}"


def _rupees(amount: Decimal) -> str:
    return desk_calc._rupees(amount)


def _period(monthly_wage, last_working_day) -> tuple[Decimal, date, int, Decimal]:
    """(the monthly wage, the last working day, the days of its month, that month's wages to the last working day,
    unrounded): the last wage period, pro rata to its calendar days."""
    wage = desk_calc._dec(monthly_wage, "monthly_wage")
    if wage <= 0:
        raise CalcError("monthly_wage must be above 0")
    last = desk_calc.day_of(last_working_day, "last_working_day")
    days = calendar.monthrange(last.year, last.month)[1]
    return wage, last, days, wage * last.day / days


# ---------------------------------------------------------------------------------------------- the calculators
def leave_encashment(balance, cap, monthly_basic, divisor=None, probation_bar: bool = False) -> dict:
    """LV-07: earned leave is encashed on exit at basic pay, up to the cap: the encashable days (desk_calc's
    encashable_days) times a day's basic pay, the monthly basic pay divided by the divisor the clause writes. With no
    divisor the clause's, it refuses (NO_DAY_RATE). probation_bar is set by code from the clause, as the Desk's is."""
    days = desk_calc.encashable_days(balance, cap, probation_bar)
    basic = desk_calc._dec(monthly_basic, "monthly_basic")
    if basic <= 0:
        raise CalcError("monthly_basic must be above 0")
    if divisor is None:
        raise CalcError(NO_DAY_RATE)
    by = desk_calc._whole(divisor, "divisor", low=1, high=31)
    exact = basic * Decimal(str(days["value"])) / by
    value = exact.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    rounded = ", to the nearest rupee" if value != exact else ""
    return _result("leave_encashment", int(value), "INR",
                   f"{days['formula']}; at basic pay, {_rupees(basic)} x {desk_calc.num(days['value'])} / {by} = "
                   f"{desk_calc.inr(value)}{rounded}", ["encashment"], conditions=days["conditions"],
                   notes=["A day's basic pay is the monthly basic pay divided by the divisor LV-07 writes."],
                   days=days["value"])


def final_wages(monthly_wage, last_working_day) -> dict:
    """The wages of the last wage period, which s.17(2) has paid within two working days: the monthly rate of wages
    pro rata to the calendar days of the last working day's month, from its first day to the last working day (a wage
    period is a month at most, s.16). To the nearest rupee."""
    wage, last, days, exact = _period(monthly_wage, last_working_day)
    value = exact.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    rounded = ", to the nearest rupee" if value != exact else ""
    return _result("final_wages", int(value), "INR",
                   f"{_when(last)} is day {last.day} of {last:%B}'s {days}: {_rupees(wage)} x {last.day} / {days} = "
                   f"{desk_calc.inr(value)}{rounded}", ["wage_period", "wages_s17_2"], notes=[PRO_RATA, PAID_TO_DATE],
                   days=last.day, month_days=days)


def deduction_cap(monthly_wage, last_working_day, proposed=None) -> dict:
    """Code on Wages, 2019, s.18(3): the deductions in a wage period never pass fifty per cent of its wages. The cap
    in rupees for the last wage period (its wages as final_wages works them out, unrounded; the cap rounded down, so
    it never passes fifty per cent), and, given the total of the deductions proposed on the case, whether it passes.
    The proposed total is never written in the formula or the notes: a statement that cites the cap does not repeat
    a proposal's figure."""
    wage, last, days, exact = _period(monthly_wage, last_working_day)
    cap = (exact * DEDUCTION_SHARE).quantize(Decimal("1"), rounding=ROUND_DOWN)
    conditions, notes, passes, over = [], [CAP_WAGES, HEADS], None, None
    if proposed is not None:
        asked = desk_calc._dec(proposed, "proposed")
        if asked < 0:
            raise CalcError("proposed cannot be negative")
        passes, over = asked <= cap, max(asked - cap, Decimal(0))
        if passes:
            notes.append("The deductions proposed are within the cap.")
        else:
            conditions.append(f"The deductions proposed are over the cap: no more than {desk_calc.inr(cap)} may be "
                              f"deducted from the last wage period's wages; the excess may be recovered only as "
                              f"prescribed (s.18(4)).")
    return _result("deduction_cap", int(cap), "INR",
                   f"the last wage period's wages, {_rupees(wage)} x {last.day} / {days} = "
                   f"{_rupees(exact.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))}; fifty per cent of them is "
                   f"{desk_calc.inr(cap)}, rounded down to the rupee", ["deductions_cap", "deductions_excess"],
                   conditions=conditions, notes=notes, passes=passes,
                   over=None if over is None else int(over.quantize(Decimal("1"), rounding=ROUND_HALF_UP)))


def wages_deadline(event: str, last_working_day, state=None) -> dict:
    """Code on Wages, 2019, s.17(2), as desk_calc.statutory_deadline reads it (the same events, the same refusal, from
    the last working day), counted on the state's calendar: Monday to Friday less the state's public holidays for the
    year (shared/ff_calendar.py), a year not yet published counting the national holidays alone. The result names the
    calendar it counted on (calendar) and every holiday it skipped."""
    plain = desk_calc.statutory_deadline(event, last_working_day)          # the event check, and its refusal
    start = desk_calc.day_of(last_working_day, "last_working_day")
    where = " ".join(str(state or "").split()) or None
    got = ff_calendar.counted(start, WAGE_DAYS, where)
    due = got["due"]
    named = f" in {ff_calendar.state_of(where) or where}" if where else " (the case names no state)"
    return _result("wages_deadline", due.isoformat(), "date",
                   f"last working day {start.isoformat()} ({start:%A}), after the {str(event).strip().lower()}, "
                   f"+ {WAGE_DAYS} working days{named} = {due.isoformat()} ({due:%A})", ["wages_s17_2", "wages_s17_3"],
                   notes=ff_calendar.notes(where, got) + [n for n in plain["notes"] if n != desk_calc.NO_HOLIDAYS],
                   state=where, calendar=ff_calendar.cite(where, got),
                   skipped=[{"date": d.isoformat(), "name": name} for d, name in got["skipped"]])


def gratuity_due(last_working_day) -> dict:
    """Code on Social Security, 2020, s.56(3): gratuity is paid within thirty days from the date it becomes payable,
    which s.53(1) puts on the termination of employment: thirty calendar days from the last working day."""
    start = desk_calc.day_of(last_working_day, "last_working_day")
    due = start + timedelta(days=GRATUITY_DUE_DAYS)
    return _result("gratuity_due", due.isoformat(), "date",
                   f"payable on the termination of employment, the last working day {start.isoformat()} "
                   f"({start:%A}); + {GRATUITY_DUE_DAYS} days = {due.isoformat()} ({due:%A})",
                   ["gratuity_service", "gratuity_due"], notes=[DUE_COUNT])


# What each calculator is, in desk_calc.CALCULATORS' shape: its function; each number's one source (MESSAGE, a
# handbook clause, or PROPOSED); each date's; each word's (words: written in the message); the phrase a clause figure
# must stand in (phrases); and for a Code's calculator the instrument the passages must include (desk_law.STATUTES).
CALCULATORS: dict[str, dict] = {
    "leave_encashment": {"fn": leave_encashment,
                         "numbers": {"balance": MESSAGE, "cap": ("LV-07",), "monthly_basic": MESSAGE,
                                     "divisor": ("LV-07",)},
                         "dates": {}, "phrases": {"divisor": DAY_RATE}, "desk": "handbook", "needs": None},
    "final_wages": {"fn": final_wages, "numbers": {"monthly_wage": MESSAGE}, "dates": {"last_working_day": MESSAGE},
                    "desk": "statute", "needs": "code_on_wages_2019"},
    "deduction_cap": {"fn": deduction_cap, "numbers": {"monthly_wage": MESSAGE, "proposed": PROPOSED},
                      "dates": {"last_working_day": MESSAGE}, "desk": "statute", "needs": "code_on_wages_2019"},
    "wages_deadline": {"fn": wages_deadline, "numbers": {}, "dates": {"last_working_day": MESSAGE},
                       "words": {"state": MESSAGE}, "desk": "statute", "needs": "code_on_wages_2019"},
    "gratuity_due": {"fn": gratuity_due, "numbers": {}, "dates": {"last_working_day": MESSAGE}, "desk": "statute",
                     "needs": "code_on_social_security_2020"},
}


def calculate(name: str, found: dict | None = None, **args) -> dict:
    """One calculator by name, with its arguments (already checked by check_args) and what the check found, from which
    code sets what the model does not: that the encashment clause names basic pay, and its probation bar."""
    if name not in CALCULATORS:
        raise CalcError(f"no calculator {name!r}")
    found = found or {}
    if name == "leave_encashment" and isinstance(found.get("cap"), dict):
        text = found["cap"]["text"]
        if not _BASIC.search(text):
            raise CalcError(f"{found['cap']['clause']} does not say earned leave is encashed at basic pay: this "
                            f"calculator works at basic pay only")
        args["probation_bar"] = bool(desk_calc._BAR.search(text))
    try:
        return CALCULATORS[name]["fn"](**args)
    except TypeError as e:          # a missing or unknown argument
        raise CalcError(str(e)) from None


# ---------------------------------------------------------------------------------------------- the argument check
def _in_phrase(want: Decimal, codes, passages, rx) -> dict | None:
    """desk_calc._in_clause, but the figure must stand inside the phrase rx matches (a day's rate: "divided by 30")."""
    for i, p in enumerate(passages or (), 1):
        if not isinstance(p, dict) or p.get("doc_type") != "policy":
            continue
        for code in codes:
            text = desk_calc.clause_text(p, code)
            if text and any(want in desk_calc.numbers_in(m.group(1)) for m in rx.finditer(text)):
                return {"n": i, "clause": code, "text": text}
    return None


def _named(word: str, message: str) -> bool:
    return bool(word) and bool(re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", message or "", re.I))


def check_args(name: str, args: dict, passages, message: str) -> tuple[list[str], dict]:
    """(refusals, found) for one calculator call, as desk_calc.check_args gives them for its own: a fact about the
    person written in the message, a handbook figure in its clause (a day's rate inside its phrase), a date the message
    states, a word (the state) the message names. A PROPOSED number is taken as given (found "proposed"): the Case
    Room's binding holds it to the case's proposals. A word the calculator checks itself (event) is not checked here."""
    spec = CALCULATORS[name]
    refused, found = [], {}
    said_numbers, said_dates = desk_calc.numbers_in(message), desk_calc.dates_in(message)
    for arg, source in spec["numbers"].items():
        if args.get(arg) is None:
            continue
        try:
            want = desk_calc._dec(args[arg], arg).normalize()
        except CalcError as e:
            refused.append(str(e))
            continue
        if source == MESSAGE:
            if want in said_numbers:
                found[arg] = MESSAGE
            else:
                refused.append(f"{arg} = {desk_calc.num(want)} is a fact about the person that their message does not "
                               f"state: ask them for it")
            continue
        if source == PROPOSED:
            if want < 0:
                refused.append(f"{arg} cannot be negative")
            else:
                found[arg] = PROPOSED
            continue
        rx = spec.get("phrases", {}).get(arg)
        hit = _in_phrase(want, source, passages, rx) if rx else desk_calc._in_clause(want, source, passages)
        if hit:
            found[arg] = hit
        elif rx:
            refused.append(f"{arg} = {desk_calc.num(want)} is not a day's rate {' or '.join(source)} writes (\"divided "
                           f"by\" a number) in a handbook passage this turn read: none is assumed")
        else:
            refused.append(f"{arg} = {desk_calc.num(want)} is not written in {' or '.join(source)} of a handbook "
                           f"passage this turn read: search for that clause and use the figure it states")
    for arg in spec["dates"]:
        if args.get(arg) is None:
            continue
        try:
            want_day = desk_calc.day_of(args[arg], arg)
        except CalcError as e:
            refused.append(str(e))
            continue
        if want_day in said_dates:
            found[arg] = MESSAGE
        else:
            refused.append(f"{arg} = {want_day.isoformat()} is not a date the person's message states (a date is "
                           f"read day first): ask them for it")
    for arg in spec.get("words", {}):
        if args.get(arg) is None:
            continue
        word = " ".join(str(args[arg]).split())
        if _named(word, message):
            found[arg] = MESSAGE
        else:
            refused.append(f"{arg} = {word!r} is not what the person's message names: ask them for it")
    return refused, found


# ---------------------------------------------------------------------------------------------- the selftest
def selftest() -> int:
    failures = []

    def check(ok: bool, what: str) -> None:
        print(("ok    " if ok else "FAIL  ") + what)
        if not ok:
            failures.append(what)

    for key, r in RULES.items():
        for tenant in ("acme", "zeta"):                 # each tenant holds its own copy of the Code
            rel = f"{tenant}/{r['file'].split('/', 1)[1]}"
            got = desk_calc._squash(desk_calc._corpus_text(rel, r["lines"]))
            check(desk_calc._squash(r["quote"]) in got, f"{key}: {rel}:{r['lines']} says it")
    check(DEDUCTION_SHARE == Decimal("0.5") and "fifty per cent" in RULES["deductions_cap"]["quote"], "fifty per cent")
    check(GRATUITY_DUE_DAYS == 30 and "thirty days" in RULES["gratuity_due"]["quote"], "thirty days (s.56(3))")
    check("more than a month" in RULES["wage_period"]["quote"], "a wage period is a month at most (s.16)")
    check("on the termination of his employment" in desk_calc.RULES["gratuity_service"]["quote"],
          "gratuity is payable on the termination of employment (s.53(1))")

    sheet = ("Exit: resignation. Last working day: 20 November 2026. Works in Karnataka. Monthly wage: Rs 52,000. "
             "Monthly basic pay: Rs 26,000. Earned leave balance: 50 days.")
    for rel in ("acme/hr_policy_2026.md", "zeta/hr_policy_zeta_2026.md"):
        lv07 = desk_calc._clause_passage(rel, "LV-07")
        text = desk_calc.clause_text(lv07, "LV-07")
        cap = 45 if rel.startswith("acme") else 20
        check(bool(_BASIC.search(text)) and not DAY_RATE.search(text), f"{rel} LV-07: at basic pay, no day's rate")
        why = check_args("leave_encashment", {"balance": 50, "cap": cap, "monthly_basic": 26000, "divisor": cap},
                         [lv07], sheet)[0]
        check(why and why[0].startswith(f"divisor = {cap} is not a day's rate LV-07 writes"),
              f"{rel}: the cap {cap} is not borrowed as a day's rate")
    rate = {"text": "LV-07 — Leave on exit\nEarned leave is encashed on exit at basic pay, capped at 45 days, a day's "
                    "basic pay being the monthly basic pay divided by 30. Leave cannot be encashed during probation.",
            "section": "LV-07 — Leave on exit", "doc_type": "policy"}
    args = {"balance": 50, "cap": 45, "monthly_basic": 26000, "divisor": 30}
    refused, found = check_args("leave_encashment", args, [rate], sheet)
    le = calculate("leave_encashment", found=found, **args) if not refused else {}
    check(not refused and le.get("value") == 39000 and le.get("cites") == "LV-07"
          and desk_calc._multiplies_out(le.get("formula", "")) and le.get("conditions"),
          "a clause that writes a day's rate: Rs 26,000 x 45 / 30 = Rs 39,000, LV-07's probation bar a condition")
    check(bool(check_args("leave_encashment", {**args, "divisor": 45}, [rate], sheet)[0]),
          "45, the cap, is not the day's rate even where the clause writes one")
    check(_raises(lambda: leave_encashment(50, 45, 26000)), "no divisor, no figure: none is assumed")

    fw = final_wages(52000, "2026-12-04")
    check(fw["value"] == 6710 and desk_calc._multiplies_out(fw["formula"]) and fw["unit"] == "INR",
          "final wages: Rs 52,000 x 4 / 31 = Rs 6,710 (4 December is day 4 of 31)")
    check(fw["cites"] == "Code on Wages, 2019, s.16, s.17(2)" and PRO_RATA in fw["notes"], "final wages cite s.16, "
                                                                                            "s.17(2), pro rata")
    check(final_wages(52000, "2026-11-20")["value"] == 34667 and final_wages(30000, "2026-11-30")["value"] == 30000,
          "Rs 52,000 x 20 / 30 = Rs 34,667; a whole month is the monthly wage")
    over = deduction_cap(52000, "2026-11-20", 24000)
    check((over["value"], over["passes"], over["over"]) == (17333, False, 6667) and over["conditions"]
          and "24,000" not in over["formula"] + " ".join(over["notes"] + over["conditions"]),
          "the cap: fifty per cent of Rs 34,666.67 is Rs 17,333; Rs 24,000 proposed fails it, and is never written")
    check(deduction_cap(52000, "2026-11-20", 17333)["passes"] is True
          and deduction_cap(52000, "2026-11-20")["passes"] is None, "at the cap passes; no proposal, no verdict")
    check(over["cites"] == "Code on Wages, 2019, s.18(3), s.18(4)", "the cap cites s.18(3) and s.18(4)")
    check(deduction_cap(47000, "2026-12-24", 35000)["value"] == 18193, "Rs 47,000 x 24 / 31 = Rs 36,387.10: "
                                                                        "the cap Rs 18,193, rounded down")
    k = wages_deadline("resignation", "2026-12-24", "Karnataka")
    check(k["value"] == "2026-12-29" and "Christmas" in k["calendar"] and desk_calc.NO_HOLIDAYS not in k["notes"],
          "wages: Thursday 24 December 2026 + 2 working days in Karnataka = Tuesday 29 December (Christmas)")
    check(wages_deadline("resignation", "2026-10-19", "Karnataka")["value"] == "2026-10-23"
          and wages_deadline("resignation", "2026-10-19", "Tamil Nadu")["value"] == "2026-10-22",
          "a holiday moves the date by state: Karnataka 23 October, Tamil Nadu 22 October")
    check(wages_deadline("resignation", "2026-12-04", "Karnataka")["value"]
          == desk_calc.statutory_deadline("resignation", "2026-12-04")["value"] == "2026-12-08",
          "no holiday in between: the Desk's own date")
    check(_raises(lambda: wages_deadline("expiry", "2026-11-30", "Karnataka")), "an event s.17(2) does not name")
    check(gratuity_due("2026-12-04")["value"] == "2027-01-03"
          and gratuity_due("2026-12-04")["cites"] == "Code on Social Security, 2020, s.53(1), s.56(3)",
          "gratuity due: 4 December 2026 + 30 days = 3 January 2027")

    check(check_args("final_wages", {"monthly_wage": 52000, "last_working_day": "2026-11-20"}, [], sheet)
          == ([], {"monthly_wage": MESSAGE, "last_working_day": MESSAGE}), "the wage and the date from the sheet")
    check(bool(check_args("final_wages", {"monthly_wage": 60000, "last_working_day": "2026-11-20"}, [], sheet)[0]),
          "a wage the sheet does not write is refused")
    check(bool(check_args("gratuity_due", {"last_working_day": "2026-11-21"}, [], sheet)[0]),
          "a date the sheet does not write is refused")
    check(check_args("wages_deadline", {"event": "resignation", "last_working_day": "2026-11-20", "state": "Gujarat"},
                     [], sheet)[0] == ["state = 'Gujarat' is not what the person's message names: ask them for it"],
          "a state the sheet does not name is refused")
    check(check_args("deduction_cap", {"monthly_wage": 52000, "last_working_day": "2026-11-20", "proposed": 24000},
                     [], sheet)[1].get("proposed") == PROPOSED, "a proposal's total is taken for the binding to hold")
    check(bool(check_args("deduction_cap", {"monthly_wage": 52000, "last_working_day": "2026-11-20",
                                            "proposed": -1}, [], sheet)[0]), "a negative proposal is refused")
    print(f"{len(failures)} failed" if failures else "every rule says what its corpus line says, and the figures hold")
    return 1 if failures else 0


def _raises(fn) -> bool:
    try:
        fn()
    except CalcError:
        return True
    return False


if __name__ == "__main__":
    if sys.argv[1:] != ["--selftest"]:
        print("usage: python shared/ff_calc.py --selftest", file=sys.stderr)
        sys.exit(2)
    sys.exit(selftest())
