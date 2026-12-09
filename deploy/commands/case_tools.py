"""The Case Room's calculator tools (Phase 2): shared/ff_calc.py's calculators as LangChain tools, for the reckoner,
L+'s agent and A* (commands/case_room.py), beside the Desk's own eight (services/chat/desk_agent.py, which this module
leaves as it is: the lessons count its tools).

    leave_encashment   LV-07 in rupees: refuses until a clause writes a day's rate (ff_calc.NO_DAY_RATE)
    final_wages        the last wage period's wages, pro rata to its calendar days
    deduction_cap      fifty per cent of them, s.18(3), and whether the proposed total passes it
    wages_deadline     s.17(2)'s two working days on the state's calendar (shared/ff_calendar.py)
    gratuity_due       s.56(3): thirty days from the last working day

Each tool is desk_agent's _calc step for step, on ff_calc: the tenant, the ledger and the message come from the
ToolRuntime context (desk_agent._ctx), never from an argument the model writes; the argument check (ff_calc.check_args)
on the dispatch's own ledger and message; a Code's calculator only once a passage of that Code is in the ledger; then
ff_calc.calculate. A refusal is a ToolException, an error result the model reads; a result is appended to
ctx["desk_calcs"] under the Desk's lock, once the call is inside its budget (limits.may_commit()), where the Case
Room's registrar reads it and checks it again against the board.

Needs the chat image's pins (langchain, langgraph): commands/case_room.py imports this inside the nodes that use it.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

KIT = Path(__file__).resolve().parents[1]
for _p in (str(KIT / "services" / "chat"), str(KIT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from langchain_core.tools import ToolException, tool  # noqa: E402

try:
    from langchain.tools import ToolRuntime          # langchain 1.x re-exports langgraph's
except ImportError:                                   # a bare langgraph install
    from langgraph.prebuilt.tool_node import ToolRuntime

import desk_agent  # noqa: E402
import limits  # noqa: E402
from shared import desk_calc, desk_law, ff_calc  # noqa: E402

# What a statement calls each result (desk_agent.LABELS' words for the Desk's own).
LABELS = {"leave_encashment": "Earned leave encashed on exit, in rupees",
          "final_wages": "Final wages for the last month", "deduction_cap": "Deductions capped at",
          "wages_deadline": "Wages due by", "gratuity_due": "Gratuity due by"}


def label(calculator: str) -> str:
    """A result's label: the Desk's for its own calculators, this module's for ff_calc's."""
    return desk_agent.LABELS.get(calculator) or LABELS.get(calculator) or calculator


def _where(value) -> str:
    """Where an argument came from, as desk_agent._calc writes it: your message, a clause and its passage's [n], or
    the case's proposals."""
    if value == desk_calc.MESSAGE:
        return "your message"
    if value == ff_calc.PROPOSED:
        return "the case's proposals"
    return f"{value['clause']} [{value['n']}]"


def _calc(runtime, name: str, **args) -> dict:
    """One calculator: the argument check, the Code's text for a Code's calculator, then ff_calc. desk_agent._calc's
    steps on ff_calc's calculators. A refusal is a ToolException: an error result the model reads, with status
    "error"."""
    ctx = desk_agent._ctx(runtime)
    if name not in ctx["desk_tools"]:
        raise ToolException(f"{name} is not one of this desk's calculators")
    with desk_agent._LOCK:
        ledger = [dict(p) for p in ctx["desk_ledger"]]       # in ledger order: the i-th is passage [i]
    refused, found = ff_calc.check_args(name, args, ledger, ctx["desk_message"])
    if refused:
        raise ToolException("refused: " + " ".join(refused))
    need = ff_calc.CALCULATORS[name]["needs"]
    held = {desk_law.statute_of(p.get("source_uri") or "") for p in ledger if p.get("doc_type") == "statute"}
    if need and need not in held:
        raise ToolException(f"refused: this calculator runs on the {desk_law.STATUTES[need]['title']}, which no "
                            f"passage of this turn holds: search for its section first")
    given = {k: v for k, v in args.items() if v is not None}
    try:
        result = ff_calc.calculate(name, found=found, **given)
    except desk_calc.CalcError as e:
        raise ToolException(str(e)) from None
    result = {**result, "args": given, "found": {k: _where(v) for k, v in found.items()}}
    if limits.may_commit():
        with desk_agent._LOCK:
            ctx["desk_calcs"].append(result)
    return result


@tool
def leave_encashment(balance: float, cap: float, monthly_basic: float, divisor: float | None = None,
                     runtime: ToolRuntime = None) -> dict:
    """Earned leave encashed on exit, in rupees, at basic pay (LV-07): the balance up to the handbook's cap, times a
    day's basic pay, the monthly basic pay divided by the day's rate the clause writes. Refuses when the clause writes
    no day's rate.

    Args:
        balance: The earned-leave balance in days, as the fact sheet states it
        cap: The most days encashed on exit, as LV-07 of a handbook passage states it
        monthly_basic: The monthly basic pay in rupees, as the fact sheet states it
        divisor: The number LV-07 of a handbook passage divides the monthly basic pay by for a day's rate
    """
    return _calc(runtime, "leave_encashment", balance=balance, cap=cap, monthly_basic=monthly_basic, divisor=divisor)


@tool
def final_wages(monthly_wage: float, last_working_day: str, runtime: ToolRuntime = None) -> dict:
    """The wages of the last wage period, which the Code on Wages, 2019, section 17(2) has paid within two working
    days: the monthly wage pro rata to the calendar days of the last working day's month, up to that day.

    Args:
        monthly_wage: The monthly rate of wages last drawn, in rupees, as the fact sheet states it
        last_working_day: The last working day, YYYY-MM-DD, as the fact sheet states it
    """
    return _calc(runtime, "final_wages", monthly_wage=monthly_wage, last_working_day=last_working_day)


@tool
def deduction_cap(monthly_wage: float, last_working_day: str, proposed: float | None = None,
                  runtime: ToolRuntime = None) -> dict:
    """The most that may be deducted from the last wage period's wages, fifty per cent of them (Code on Wages, 2019,
    section 18(3)), and whether the total of the deductions proposed on the case passes it.

    Args:
        monthly_wage: The monthly rate of wages last drawn, in rupees, as the fact sheet states it
        last_working_day: The last working day, YYYY-MM-DD, as the fact sheet states it
        proposed: The total of the deductions proposed on the case, in rupees
    """
    return _calc(runtime, "deduction_cap", monthly_wage=monthly_wage, last_working_day=last_working_day,
                 proposed=proposed)


@tool
def wages_deadline(event: Literal["removal", "dismissal", "retrenchment", "resignation"], last_working_day: str,
                   state: str | None = None, runtime: ToolRuntime = None) -> dict:
    """The date by which wages are due under the Code on Wages, 2019, section 17(2): two working days from the last
    working day, counted Monday to Friday less the public holidays of the state the employee works in. In a full and
    final case, use this one rather than statutory_deadline.

    Args:
        event: What ended the employment
        last_working_day: The last working day, YYYY-MM-DD, as the fact sheet states it
        state: The state or union territory the employee works in, as the fact sheet names it
    """
    return _calc(runtime, "wages_deadline", event=event, last_working_day=last_working_day, state=state)


@tool
def gratuity_due(last_working_day: str, runtime: ToolRuntime = None) -> dict:
    """The date by which gratuity is due under the Code on Social Security, 2020, section 56(3): thirty days from the
    date it becomes payable, the termination of employment.

    Args:
        last_working_day: The last working day, YYYY-MM-DD, as the fact sheet states it
    """
    return _calc(runtime, "gratuity_due", last_working_day=last_working_day)


CALCULATORS = {t.name: t for t in (leave_encashment, final_wages, deduction_cap, wages_deadline, gratuity_due)}
for _t in CALCULATORS.values():
    _t.handle_tool_error = True          # a ToolException is an error result the model reads, not a failed turn
