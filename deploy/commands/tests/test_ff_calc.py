"""The Case Room's law and arithmetic (Phase 2): shared/ff_calc.py's calculators in rupees and on the state's calendar,
shared/ff_calendar.py's lists of public holidays, and commands/case_tools.py, which hands them to the reckoner, L+'s
agent and A*.

    python -m unittest commands/tests/test_ff_calc.py -v           # from deploy/

The first half needs the standard library only and runs in CI's shared interpreter: each calculator's figure and a
refusal of each (a wage the sheet does not write, a state it does not name, a day's rate LV-07 does not write, a
negative proposal, a date nobody stated); the deduction cap passing and failing, and never writing the proposal's
figure; a holiday moving the wage date in two states; a year not yet published counting the national holidays alone;
the rules each quoted at their corpus lines (the selftests, and a doctored quote failing one); the registrar admitting
the new derivations and refusing a state or a proposed total that is not the case's; the paused clock on the
calendar.

The second half needs the chat image's pins (pip install -r services/chat/requirements.txt): case_tools through a real
tool call in the reckoner's loop on the scripted model, its results on the dispatch's desk_calcs; a refusal there, an
error result the model reads; a calculator the dispatch does not hold and a Code not on the board refused by _calc;
and the damage case through the swarm, its wage clock moved by Christmas and its cap over the proposal. Without the
pins that half is skipped and says so; with DOCUMIND_REQUIRE_LIBS=1 a missing pin is an error.

No test calls a model or a cloud API.
"""
from __future__ import annotations

import copy
import importlib.util
import io
import logging
import os
import sys
import types
import unittest
import warnings
from contextlib import redirect_stdout
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
for p in (str(KIT / "commands"), str(KIT / "services/chat"), str(KIT / "evals"), str(KIT)):
    if p not in sys.path:
        sys.path.insert(0, p)
import case_room as cr  # noqa: E402 - the standard library and shared/ only, at import
from shared import desk_calc, ff_calc, ff_calendar, ff_case  # noqa: E402

FRAMEWORKS = all(importlib.util.find_spec(m) for m in ("langchain", "langgraph", "langchain_google_genai"))
REQUIRE = os.environ.get("DOCUMIND_REQUIRE_LIBS") == "1"
PINS = "needs the chat image's pins: pip install -r services/chat/requirements.txt"
CASES = {c["id"]: c for c in cr.load_cases()}
DAMAGE = CASES["ff-acme-damage-deduction"]
SHEET = ("Exit: resignation. Last working day: 24 December 2026. Works in Karnataka. Monthly wage: Rs 47,000. "
         "Monthly basic pay: Rs 26,000. Earned leave balance: 50 days.")


def lv07(tenant: str = "acme") -> dict:
    """A tenant's LV-07, as the lane's chunk of its handbook."""
    rel = {"acme": "acme/hr_policy_2026.md", "zeta": "zeta/hr_policy_zeta_2026.md"}[tenant]
    return desk_calc._clause_passage(rel, "LV-07")


RATE = {"text": "LV-07 — Leave on exit\nEarned leave is encashed on exit at basic pay, capped at 45 days, a day's "
                "basic pay being the monthly basic pay divided by 30. Leave cannot be encashed during probation.",
        "section": "LV-07 — Leave on exit", "doc_type": "policy"}         # a clause that writes a day's rate


def code(rule: str, tenant: str = "acme", n: int = 1) -> dict:
    """A Code's passage holding a rule's words, as the statute scout finds one."""
    r = desk_calc.RULES[rule]
    stem = r["file"].rsplit("/", 1)[-1].replace(".md", ".pdf")
    return {"chunk_id": f"{rule}-chunk", "source_uri": f"gs://documind-ai-YOUR-ID-uploads/{tenant}/{stem}",
            "doc_type": "statute", "section": None, "text": r["quote"], "n": n}


# ================================================================== the standard-library half
class TheCalculators(unittest.TestCase):
    def test_leave_encashment_works_only_from_a_rate_the_clause_writes(self):
        args = {"balance": 50, "cap": 45, "monthly_basic": 26000, "divisor": 30}
        refused = ff_calc.check_args("leave_encashment", args, [lv07()], SHEET)[0]
        self.assertEqual(refused, ["divisor = 30 is not a day's rate LV-07 writes (\"divided by\" a number) in a "
                                   "handbook passage this turn read: none is assumed"])
        self.assertTrue(ff_calc.check_args("leave_encashment", {**args, "divisor": 45}, [lv07()], SHEET)[0],
                        "LV-07's cap is not a day's rate")
        with self.assertRaises(desk_calc.CalcError) as no:
            ff_calc.leave_encashment(50, 45, 26000)
        self.assertEqual(str(no.exception), ff_calc.NO_DAY_RATE)
        refused, found = ff_calc.check_args("leave_encashment", args, [RATE], SHEET)
        self.assertEqual((refused, found["divisor"]["clause"], found["balance"]), ([], "LV-07", ff_calc.MESSAGE))
        got = ff_calc.calculate("leave_encashment", found=found, **args)
        self.assertEqual((got["value"], got["unit"], got["cites"]), (39000, "INR", "LV-07"))
        self.assertTrue(got["conditions"])                                 # LV-07 bars encashment during probation
        plain = {**RATE, "text": RATE["text"].replace("at basic pay", "at gross pay")}
        found = ff_calc.check_args("leave_encashment", args, [plain], SHEET)[1]
        with self.assertRaises(desk_calc.CalcError):
            ff_calc.calculate("leave_encashment", found=found, **args)     # this calculator works at basic pay only

    def test_final_wages_pro_rata_and_a_wage_nobody_stated(self):
        got = ff_calc.final_wages(47000, "2026-12-24")
        self.assertEqual((got["value"], got["unit"]), (36387, "INR"))
        self.assertTrue(got["formula"].endswith("Rs 47,000 x 24 / 31 = Rs 36,387, to the nearest rupee"))
        self.assertEqual(got["cites"], "Code on Wages, 2019, s.16, s.17(2)")
        args = {"monthly_wage": 47000, "last_working_day": "2026-12-24"}
        self.assertEqual(ff_calc.check_args("final_wages", args, [], SHEET),
                         ([], {"monthly_wage": "message", "last_working_day": "message"}))
        refused = ff_calc.check_args("final_wages", {"monthly_wage": 26001, "last_working_day": "2026-12-24"}, [],
                                     SHEET)[0]
        self.assertEqual(refused, ["monthly_wage = 26001 is a fact about the person that their message does not "
                                   "state: ask them for it"])

    def test_the_deduction_cap_passes_fails_and_never_writes_the_proposal(self):
        over = ff_calc.deduction_cap(47000, "2026-12-24", 35000)
        self.assertEqual((over["value"], over["passes"], over["over"]), (18193, False, 16807))
        printed = " ".join([over["formula"], *over["notes"], *over["conditions"]])
        self.assertNotIn("35,000", printed)
        self.assertNotIn(35000, desk_calc.numbers_in(printed))
        self.assertIn("over the cap", over["conditions"][0])
        within = ff_calc.deduction_cap(47000, "2026-12-24", 18193)
        self.assertEqual((within["passes"], within["conditions"]), (True, []))
        self.assertIsNone(ff_calc.deduction_cap(47000, "2026-12-24")["passes"])
        self.assertEqual(over["cites"], "Code on Wages, 2019, s.18(3), s.18(4)")
        args = {"monthly_wage": 47000, "last_working_day": "2026-12-24", "proposed": -5}
        self.assertEqual(ff_calc.check_args("deduction_cap", args, [], SHEET)[0], ["proposed cannot be negative"])
        found = ff_calc.check_args("deduction_cap", {**args, "proposed": 35000}, [], SHEET)[1]
        self.assertEqual(found["proposed"], ff_calc.PROPOSED)       # the binding holds it to the case's proposals

    def test_the_wage_clock_on_the_states_calendar(self):
        got = ff_calc.wages_deadline("resignation", "2026-12-24", "Karnataka")
        self.assertEqual(got["value"], "2026-12-29")
        self.assertEqual(got["skipped"], [{"date": "2026-12-25", "name": "Christmas"}])
        self.assertIn("Karnataka's public holidays for 2026", got["calendar"])
        self.assertNotIn(desk_calc.NO_HOLIDAYS, got["notes"])
        self.assertEqual(desk_calc.statutory_deadline("resignation", "2026-12-24")["value"], "2026-12-28")
        refused = ff_calc.check_args("wages_deadline", {"event": "resignation", "last_working_day": "2026-12-24",
                                                        "state": "Delhi"}, [], SHEET)[0]
        self.assertEqual(refused, ["state = 'Delhi' is not what the person's message names: ask them for it"])
        with self.assertRaises(desk_calc.CalcError) as no:
            ff_calc.wages_deadline("expiry", "2026-11-30", "Gujarat")
        self.assertIn("the events section 17(2) counts from", str(no.exception))

    def test_the_gratuity_clock_is_a_calculation(self):
        got = ff_calc.gratuity_due("2026-12-04")
        self.assertEqual((got["value"], got["unit"]), ("2027-01-03", "date"))
        self.assertEqual(got["cites"], "Code on Social Security, 2020, s.53(1), s.56(3)")
        self.assertEqual(ff_case.gratuity_due("2026-12-04"), got["value"])
        self.assertTrue(ff_calc.check_args("gratuity_due", {"last_working_day": "2026-12-23"}, [], SHEET)[0])


class TheCalendar(unittest.TestCase):
    def test_a_holiday_moves_the_wage_date_in_two_states(self):
        day = desk_calc.day_of("2026-10-19", "day")
        self.assertEqual(str(ff_calendar.working_days_after(day, 2, "Karnataka")), "2026-10-23")   # 20 and 21 Oct
        self.assertEqual(str(ff_calendar.working_days_after(day, 2, "Tamil Nadu")), "2026-10-22")  # 20 Oct
        self.assertEqual(str(ff_calendar.working_days_after(day, 2, "Gujarat")), "2026-10-22")
        self.assertEqual(ff_calc.wages_deadline("resignation", "2026-12-24", "Maharashtra")["value"], "2026-12-29")
        plain = ff_calc.wages_deadline("resignation", "2026-12-24", "Kerala")       # no list is held for it
        self.assertEqual(plain["value"], "2026-12-28")
        self.assertIn("No holiday list is held for Kerala", plain["notes"][0])

    def test_a_year_not_yet_published_counts_the_national_holidays_and_says_so(self):
        got = ff_calc.wages_deadline("resignation", "2027-01-25", "Karnataka")
        self.assertEqual(got["value"], "2027-01-28")                              # 26 January skipped
        self.assertIn("Karnataka's list for 2027 was not published", got["notes"][0])
        self.assertIn("not yet published", got["calendar"])
        delhi = ff_calc.wages_deadline("resignation", "2027-03-22", "Delhi")      # the DoPT list for 2027 is out
        self.assertEqual(delhi["value"], "2027-03-25")

    def test_every_list_has_its_official_source_and_reading_date(self):
        for state in ("Karnataka", "Maharashtra", "Tamil Nadu", "Delhi", "Gujarat", "Uttar Pradesh"):
            for year in (2026, 2027):
                e = ff_calendar.entry(state, year)
                src = ff_calendar.SOURCES[e["source"]]
                with self.subTest(state=state, year=year):
                    self.assertTrue(src["url"].startswith("https://") and src["read"] == ff_calendar.READ)
                    self.assertIn(e["status"], (ff_calendar.PUBLISHED, ff_calendar.UNPUBLISHED))
        self.assertEqual(ff_calendar.status("Delhi", 2027), ff_calendar.PUBLISHED)
        self.assertEqual(ff_calendar.status("Karnataka", 2027), ff_calendar.UNPUBLISHED)


class TheRules(unittest.TestCase):
    def test_the_selftests_read_every_quote_at_its_lines(self):
        for test in (ff_calc.selftest, ff_calendar.selftest, desk_calc.selftest):
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(test(), 0, out.getvalue())

    def test_a_quote_the_corpus_does_not_hold_fails_the_selftest(self):
        saved = ff_calc.RULES["deductions_cap"]["quote"]
        try:
            ff_calc.RULES["deductions_cap"]["quote"] = saved.replace("fifty per cent", "sixty per cent")
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(ff_calc.selftest(), 1)
            self.assertIn("FAIL  deductions_cap: acme/code_on_wages_2019.md:552-554 says it", out.getvalue())
        finally:
            ff_calc.RULES["deductions_cap"]["quote"] = saved

    def test_a_listed_day_that_is_not_its_date_fails_the_calendar(self):
        days = ff_calendar.CALENDARS["Karnataka"][2026]["holidays"]
        try:
            ff_calendar.CALENDARS["Karnataka"][2026]["holidays"] = days[:-1] + (("2026-12-25", "Thursday",
                                                                                 "Christmas"),)
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(ff_calendar.selftest(), 1)
            self.assertIn("FAIL  Karnataka 2026: every date is in 2026 and on the day the list writes", out.getvalue())
        finally:
            ff_calendar.CALENDARS["Karnataka"][2026]["holidays"] = days


class TheRegistrar(unittest.TestCase):
    def derivation(self, line: str) -> dict:
        ln = next(x for x in DAMAGE["lines"] if x["line"] == line)
        return {"line": line, **ff_calc.calculate(ln["calculator"], **ln["args"]), "args": dict(ln["args"])}

    def test_the_registrar_admits_the_new_lines_and_refuses_what_is_not_the_cases(self):
        facts, sheet = DAMAGE["facts"], ff_case.sheet(DAMAGE["facts"])
        ledger = [code("wages_s17_2", n=1), code("gratuity_rate", n=2)]
        for line in ("final_wages", "deduction_cap", "wages_due", "gratuity_due"):
            with self.subTest(line):
                self.assertIsNone(cr.refuse_derivation("reckoner", self.derivation(line), facts, sheet, ledger))
        wages = self.derivation("wages_due")
        self.assertEqual(cr.refuse_derivation("reckoner", {**wages, "args": {**wages["args"], "state": "Gujarat"}},
                                              facts, sheet, ledger), "state = Gujarat is not the case's state "
                                                                     "(Karnataka)")
        cap = self.derivation("deduction_cap")
        self.assertEqual(cr.refuse_derivation("reckoner", {**cap, "args": {**cap["args"], "proposed": 1000}}, facts,
                                              sheet, ledger), "proposed = 1000 is not the case's proposed_deductions "
                                                              "(35000)")
        alone = {k: v for k, v in cap["args"].items() if k != "proposed"}      # a live reckoner sees no proposal
        bare = {"line": "deduction_cap", **ff_calc.calculate("deduction_cap", **alone), "args": alone}
        self.assertEqual((bare["passes"], cr.refuse_derivation("reckoner", bare, facts, sheet, ledger)), (None, None))
        self.assertIn("which no passage on the board holds",
                      cr.refuse_derivation("reckoner", self.derivation("gratuity_due"), facts, sheet, ledger[:1]))
        self.assertEqual(cr.refuse_derivation("reckoner", {**wages, "value": "2026-12-28"}, facts, sheet, ledger),
                         "wages_deadline returns 2026-12-29, not 2026-12-28")

    def test_a_paused_clock_counts_on_the_calendar(self):
        clocks = cr.clocks_for(DAMAGE["facts"], [], paused=True)
        self.assertEqual([(c["clock"], c["due"], c["from"]) for c in clocks],
                         [("wages_due", "2026-12-29", "code"), ("gratuity_due", "2027-01-23", "code")])
        self.assertIn("Christmas", clocks[0]["calendar"])

    def test_the_lines_and_the_binding(self):
        self.assertEqual([ln["line"] for ln in ff_case.lines_for(DAMAGE["facts"])],
                         ["notice_end", "leave_encashed", "gratuity", "final_wages", "deduction_cap", "wages_due",
                          "gratuity_due"])
        self.assertEqual(ff_case.fact(DAMAGE["facts"], "proposed_deductions"), 35000)
        under = CASES["ff-acme-under-five-years"]["facts"]
        self.assertNotIn("gratuity_due", [ln["line"] for ln in ff_case.lines_for(under)])   # ruled out
        basic = {**DAMAGE["facts"], "basic_pay": 26000}
        self.assertIn("leave_encashment", [ln["line"] for ln in ff_case.lines_for(basic)])
        self.assertIn("Monthly basic pay: Rs 26,000.", ff_case.sheet(basic))
        self.assertNotIn("35,000", ff_case.sheet(DAMAGE["facts"]))                           # a proposal is no fact


# ================================================================== the chat image's pins
@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        warnings.filterwarnings("ignore")
        logging.disable(logging.CRITICAL)
        import case_tools
        import limits
        cls.ct, cls.limits = case_tools, limits

    @classmethod
    def tearDownClass(cls):
        logging.disable(logging.NOTSET)

    def reckon(self, case: dict, lines: list[str]):
        """One reckoner dispatch over the Desk's calculators and case_tools', on the scripted model."""
        import desk_agent
        tools = list(desk_agent.CALCULATORS.values()) + list(self.ct.CALCULATORS.values())
        ledger = [code("wages_s17_2", case["tenant"], 1), code("gratuity_rate", case["tenant"], 2)]
        sheet = ff_case.sheet(case["facts"])
        meter = self.limits.Meter(max_model_calls=20, budget_inr=10.0, deadline_s=100.0, model=cr.MODEL)
        ctx = cr.desk_ctx(case["tenant"], meter, cr.CLASSES["agent"], sheet, tools, ledger)
        calls: list = []
        messages = cr.tool_loop(cr.scripted(case), "reckoner", cr.reckoner_text(sheet, lines, [], ledger), ctx, tools,
                                cr.RECKONER_PROMPT, calls)
        return ctx, messages

    def test_a_tool_call_runs_the_calculator_through_the_argument_check(self):
        ctx, messages = self.reckon(copy.deepcopy(DAMAGE), ["final_wages", "deduction_cap", "wages_due",
                                                            "gratuity_due"])
        got = {c["calculator"]: c for c in ctx["desk_calcs"]}
        self.assertEqual(set(got), {"final_wages", "deduction_cap", "wages_deadline", "gratuity_due"})
        self.assertEqual((got["final_wages"]["value"], got["deduction_cap"]["value"], got["deduction_cap"]["passes"]),
                         (36387, 18193, False))
        self.assertEqual(got["wages_deadline"]["value"], "2026-12-29")
        self.assertEqual(got["deduction_cap"]["found"], {"monthly_wage": "your message",
                                                         "last_working_day": "your message",
                                                         "proposed": "the case's proposals"})
        self.assertEqual(cr._refusals(messages, set(ctx["desk_tools"])), [])

    def test_a_refused_argument_is_an_error_result_the_model_reads(self):
        case = copy.deepcopy(DAMAGE)
        line = next(x for x in case["lines"] if x["line"] == "final_wages")
        line["args"]["monthly_wage"] = 60000                    # a wage the fact sheet does not write
        ctx, messages = self.reckon(case, ["final_wages"])
        self.assertEqual(ctx["desk_calcs"], [])
        self.assertEqual(cr._refusals(messages, set(ctx["desk_tools"])), ["final_wages"])
        from langchain_core.messages import ToolMessage
        error = next(m for m in messages if isinstance(m, ToolMessage) and m.status == "error")
        self.assertIn("refused: monthly_wage = 60000 is a fact about the person that their message does not state",
                      error.content)

    def test_calc_holds_the_dispatchs_own_calculators_and_the_codes_text(self):
        from langchain_core.tools import ToolException
        turn = types.SimpleNamespace(context={"desk_ledger": [code("gratuity_rate")], "desk_tools": ("retrieve",),
                                              "desk_message": ff_case.sheet(DAMAGE["facts"]), "desk_calcs": []})
        with self.assertRaises(ToolException) as no:
            self.ct._calc(turn, "final_wages", monthly_wage=47000, last_working_day="2026-12-24")
        self.assertIn("is not one of this desk's calculators", str(no.exception))
        turn.context["desk_tools"] = ("final_wages",)
        with self.assertRaises(ToolException) as no:
            self.ct._calc(turn, "final_wages", monthly_wage=47000, last_working_day="2026-12-24")
        self.assertIn("runs on the Code on Wages, 2019, which no passage of this turn holds", str(no.exception))
        self.assertEqual(self.ct.label("final_wages"), "Final wages for the last month")
        self.assertEqual(self.ct.label("statutory_deadline"), "Wages due by")             # the Desk's own words

    def test_the_damage_case_through_the_swarm(self):
        with cr.offline_corpus():
            rec = cr.run_case(copy.deepcopy(DAMAGE), "swarm", offline=False)
        self.assertEqual(rec["outcome"], "handed_over")
        self.assertIn("Wages due by 29 December 2026", rec["statement"])
        self.assertIn("25 December 2026, Christmas", rec["statement"])
        self.assertIn("Deductions capped at: Rs 18,193", rec["statement"])
        self.assertIn("the deductions proposed are over it", rec["statement"])
        self.assertNotIn("35,000", rec["statement"])
        self.assertEqual({c["clock"]: c["due"] for c in rec["clocks"]},
                         {"wages_due": "2026-12-29", "gratuity_due": "2027-01-23"})


if __name__ == "__main__":
    unittest.main()
