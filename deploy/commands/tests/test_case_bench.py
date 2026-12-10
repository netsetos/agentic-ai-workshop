"""The Case Room's Bench and Advocate (Phase 2, after Module 10): commands/case_bench.py, the two model roles the
Case Room's graph calls through the ask its slice binds.

    python -m unittest commands/tests/test_case_bench.py -v          # from deploy/

The first half needs the standard library only and runs in CI's shared interpreter, a fake ask in the model's place:
the contested points against the floor (every point the legal reviewer decides and no other, each reading on floor
entries and the sources they name, the employee's reading as data); the Bench's samples (two that agree stop it and
adopt the employee's reading, a split takes five and escalates, unanimity for the employer's reading escalates, an
abstention or a malformed reply is no vote, a refused call ends the sampling, each sample the same fresh text with no
note and no other vote); the scripted Bench on every case that raises a contested point, and its splits fault; each of
the Advocate's code checks passing and failing on boards made from the case set by case_room's own auditor and clocks;
the model check's labels (never refuted), its clean context and the scripted model check with its fault; the prompts,
the marks and the slot pattern case_room.py reads; and no framework imported.

The second half calls both through case_room.ask on the role's own Meter, as the graph will, and needs the chat image's
pins (pip install -r services/chat/requirements.txt): each sample one system and one user message, the recorder's
calls tagged with the role, a spent slice ending the Bench with its point escalated, and the Advocate's one call.
Without the pins that half is skipped and says so; with DOCUMIND_REQUIRE_LIBS=1 a missing pin is an error.

No test calls a model or a cloud API.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import subprocess
import sys
import unittest
import warnings
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
for p in (str(KIT / "commands"), str(KIT / "services/chat"), str(KIT)):
    if p not in sys.path:
        sys.path.insert(0, p)
import case_bench as cb  # noqa: E402 - the standard library and shared/ only
import case_room as cr  # noqa: E402 - the standard library and shared/ only, at import
from shared import desk_calc, ff_calc, ff_case, ff_floor  # noqa: E402

FRAMEWORKS = all(importlib.util.find_spec(m) for m in ("langchain", "langgraph", "langchain_google_genai"))
REQUIRE = os.environ.get("DOCUMIND_REQUIRE_LIBS") == "1"
PINS = "needs the chat image's pins: pip install -r services/chat/requirements.txt"
CASES = {c["id"]: c for c in cr.load_cases()}
BASE, HOLD = CASES["ff-acme-e3-baseline"], CASES["ff-acme-hold-for-clearance"]
# What the scouts quote for each claim: acme's clauses, and the Codes' rules as desk_calc quotes them.
QUOTES = {"NP-03": "A confirmed employee at grade E3 or above serves a notice period of 60 days.",
          "PB-02": "During probation the notice period is 15 days for either side.",
          "LV-07": "Earned leave is encashed on exit at basic pay, capped at 45 days.",
          **{rule: desk_calc.RULES[rule]["quote"] for rule in ("wages_s17_2", "gratuity_rate", "gratuity_fixed_term")}}


def evidence(case: dict) -> list[dict]:
    """The board's evidence as the scouts leave it on a case: each claim its worked lines rest on, quoted."""
    return [{"by": "statute_scout" if ln["rule"] else "handbook_scout", "claim": ln["clause"] or ln["rule"],
             "quote": QUOTES[ln["clause"] or ln["rule"]], "passage": {"chunk_id": ln["line"]}}
            for ln in case["lines"] if ln.get("calculator") and ln["status"] != "uncovered"]


def board(case: dict, facts: dict | None = None, **draft) -> dict:
    """A case's board as the swarm leaves it after a sound draft, made by case_room's own code: the derivations from
    the case's lines, the auditor's statuses, points, findings and tracks, the clock keeper's clocks, and the draft
    code writes around every slot (a line's slot filled with its formula, the rest by case_room.slot_text). facts
    change the case's facts first; draft replaces the draft's tracks, raw or statement."""
    case = copy.deepcopy(case)
    case["facts"].update(facts or {})
    der = [{"line": ln["line"], **(desk_calc if ln["calculator"] in desk_calc.CALCULATORS else ff_calc).calculate(
               ln["calculator"], **ln["args"])} for ln in case["lines"]
           if ln.get("calculator") and ln["status"] in ff_case.WORKED]
    found = cr.audit(case, evidence(case), der, [])
    b = {"case": case, "sheet": ff_case.sheet(case["facts"]), "ledger": [], "derivations": der,
         "statuses": found["statuses"], "points": found["points"], "findings": found["findings"],
         "clocks": cr.clocks_for(case["facts"], der, found["statuses"])}
    raw = cr.code_draft(cr.slots_of(b))

    def one(m):
        if m.group(1) == "line":
            return f"{m.group(2).replace('_', ' ')}: {next(d for d in der if d['line'] == m.group(2))['formula']}."
        return cr.slot_text(m.group(1), m.group(2), b)
    b["draft"] = {"tracks": found["tracks"], "raw": raw, "statement": cr.SLOT.sub(one, raw), **draft}
    return b


class Asked:
    """A fake ask: each call's (system, text) kept, and its reply from a list (its last repeated) or a function."""

    def __init__(self, replies):
        self.replies, self.sent = replies, []

    def __call__(self, system: str, text: str):
        self.sent.append((system, text))
        if callable(self.replies):
            return self.replies(system, text)
        return self.replies[min(len(self.sent), len(self.replies)) - 1]


def vote(reading) -> str:
    return json.dumps({"reading": reading})


def alternating(first: str, second: str) -> Asked:
    """A fake ask whose samples alternate between two readings, the first first."""
    asked = Asked(lambda system, text: vote(first if len(asked.sent) % 2 else second))
    return asked


def scripted(case: dict) -> Asked:
    """The scripted model as the graph's will answer the two roles: the Bench by bench_reply, its point read from the
    text it is sent and its sample counted per text; the Advocate by advocate_reply."""
    def reply(system, text):
        if system == cb.BENCH_PROMPT:
            return cb.bench_reply(case, cb.point_of(text), [t for _, t in asked.sent].count(text))
        return cb.advocate_reply(case, text)
    asked = Asked(reply)
    return asked


def with_faults(case: dict, *faults) -> dict:
    out = copy.deepcopy(case)
    out["faults"] = [{**f, "why": "a scripted fault"} for f in faults]
    return out


def kinds(found) -> list[tuple]:
    return [(f["kind"], f["finding"], f["to"]) for f in found]


# ================================================================== the standard-library half
class TheContestedPoints(unittest.TestCase):
    def test_every_point_the_legal_reviewer_decides_and_no_other(self):
        legal = {p for p, v in ff_case.POINTS.items() if v["to"] == "legal_reviewer"}
        self.assertEqual(set(cb.CONTESTED), legal)
        self.assertNotIn("advance_recovery", cb.CONTESTED)        # the payroll approver confirms an amount and a cap
        self.assertNotIn("stated_cap", cb.CONTESTED)              # People Ops decides whether a promise binds
        raised = {p for c in CASES.values() for p in c["escalations"]}
        self.assertEqual(set(cb.CONTESTED) - raised, set())       # the case set raises every one of them

    def test_each_reading_rests_on_the_floor_and_names_who_reads_it_so(self):
        for point, entry in cb.CONTESTED.items():
            with self.subTest(point):
                ids = [r["id"] for r in entry["readings"]]
                self.assertGreaterEqual(len(ids), 2)
                self.assertEqual(len(set(ids)), len(ids))
                self.assertTrue(({entry["favourable"], entry["code_reads"]} - {None}) <= set(ids))
                self.assertTrue(entry["question"].endswith("?") and entry["because"])
                self.assertTrue(set(entry["claims"]) <= set(ff_case.SEARCH))
                self.assertIn(ff_case.POINTS[point]["floor"], {k for r in entry["readings"] for k in r["floor"]})
                for r in entry["readings"]:
                    self.assertTrue(r["floor"] and set(r["floor"]) <= set(ff_floor.FLOOR), r["id"])
                    named = {s for k in r["floor"] for s in ff_floor.FLOOR[k]["sources"]}
                    for who in r["by"]:
                        if who == "proposal":
                            self.assertTrue(ff_case.POINTS[point].get("proposal"), r["id"])
                        else:
                            self.assertIn(who, named, r["id"])       # a source its own floor entry names
                    if not r["by"]:                                  # the Code's words alone: a corpus entry
                        self.assertEqual({ff_floor.FLOOR[k]["kind"] for k in r["floor"]}, {"corpus"}, r["id"])
                    self.assertEqual(("{" in r["says"]), r["id"] == "state_rule")

    def test_the_employees_reading_is_data(self):
        self.assertEqual({p: e["favourable"] for p, e in cb.CONTESTED.items()},
                         {"leave_encashment_bucket": "in_two_days", "notice_pay_recovery": "not_a_head",
                          "damage_deduction": "after_explanation", "hold_until_clearance": "pay_on_time",
                          "fixed_term_state_rule": "code_pro_rata", "fixed_term_not_expired": "payable_pro_rata",
                          "expiry_not_in_s17_2": "two_days", "gratuity_forfeiture": "not_forfeited",
                          "gratuity_deemed_fifth_year": "deemed", "statutory_leave_wages": "statute_pays",
                          "gratuity_ceiling": None})                     # above a ceiling, a person decides
        under = cb.CONTESTED["fixed_term_state_rule"]["only_under"]
        self.assertEqual(set(under), {s for s, j in ff_floor.JURISDICTIONS.items() if j["fixed_term_gratuity"]})
        for state, years in under.items():
            self.assertIn({5: "five years", 1: "one-year"}[years], ff_floor.fixed_term_rule(state))
        gujarat = CASES["ff-acme-fixed-term-gujarat"]
        self.assertEqual(cb.favourable("fixed_term_state_rule", gujarat), "code_pro_rata")     # 3 years, under 5

        def at(state, years):
            return {**gujarat, "facts": {**gujarat["facts"], "state": state, "service_years": years}}
        self.assertIsNone(cb.favourable("fixed_term_state_rule", at("Gujarat", 6)))   # which pays more: a person's
        self.assertEqual(cb.favourable("fixed_term_state_rule", at("Uttar Pradesh", 0)), "code_pro_rata")
        self.assertIsNone(cb.favourable("fixed_term_state_rule", at("Uttar Pradesh", 1)))
        self.assertIsNone(cb.favourable("fixed_term_state_rule", at("Karnataka", 3)))
        self.assertEqual(cb.favourable("hold_until_clearance", HOLD), "pay_on_time")

    def test_a_sample_reads_each_reading_with_its_source(self):
        code, state = cb.candidates("fixed_term_state_rule", CASES["ff-acme-fixed-term-gujarat"])
        self.assertEqual(code["quotes"], [desk_calc.RULES["gratuity_fixed_term"]["quote"]])
        self.assertEqual(state["says"], "The state's: Gujarat's own rule decides, as reported: five years of service "
                                        "under the contract before gratuity is payable.")
        self.assertEqual((state["quotes"], state["by"]), ([], [ff_floor.SOURCES["sam_oct_2026"]["who"]]))
        self.assertEqual(state["basis"], ff_floor.basis("fixed_term_rounding"))
        head, proposal = cb.candidates("notice_pay_recovery", CASES["ff-acme-notice-pay-recovery"])
        self.assertIn(ff_floor.FLOOR["deductions_authorised_only"]["quote"], head["quotes"])
        self.assertEqual(proposal["by"], ["the proposal on the case"])


class TheBench(unittest.TestCase):
    POINT = "hold_until_clearance"

    def bench(self, asked, **kw):
        return cb.bench(self.POINT, evidence(HOLD), HOLD, asked, **kw)

    def test_two_samples_that_agree_stop_it_and_adopt_the_employees_reading(self):
        asked = Asked([vote("pay_on_time")])
        e = self.bench(asked)
        self.assertEqual((e["status"], e["votes"], len(asked.sent), e["decider"]),
                         ("provisional", {"pay_on_time": 2, "hold": 0}, 2, None))
        self.assertEqual(e["samples"], [{"sample": 1, "reading": "pay_on_time"},
                                        {"sample": 2, "reading": "pay_on_time"}])
        self.assertIn("the reading more favourable to the employee (it pays within the two working days)", e["why"])
        self.assertEqual((e["basis"], e["favourable"]), (ff_case.point_floor(self.POINT), "pay_on_time"))
        self.assertEqual([c["id"] for c in e["candidates"]], ["pay_on_time", "hold"])

    def test_a_split_takes_five_samples_and_escalates(self):
        asked = alternating("pay_on_time", "hold")
        e = self.bench(asked)
        self.assertEqual((e["status"], e["votes"], len(asked.sent)), ("escalated", {"pay_on_time": 3, "hold": 2}, 5))
        self.assertEqual(e["why"], "the samples split (pay_on_time 3, hold 2): to the legal reviewer")
        self.assertEqual(len(self.bench(alternating("pay_on_time", "hold"), max_samples=3)["samples"]), 3)

    def test_unanimity_for_the_employers_reading_escalates(self):
        asked = Asked([vote("hold")])
        e = self.bench(asked)
        self.assertEqual((e["status"], len(asked.sent)), ("escalated", 2))           # the early stop holds here too
        self.assertEqual(e["why"], "all 2 samples chose hold, and the employee's reading is pay_on_time: to the "
                                   "legal reviewer")
        gujarat = CASES["ff-acme-fixed-term-gujarat"]
        six = {**gujarat, "facts": {**gujarat["facts"], "service_years": 6}}       # no reading is the employee's
        e = cb.bench("fixed_term_state_rule", [], six, Asked([vote("code_pro_rata")]))
        self.assertEqual(e["status"], "escalated")
        self.assertIn("turns on figures no calculator works out", e["why"])

    def test_an_abstention_or_a_malformed_reply_is_no_vote(self):
        replies = ["I would hold it.", vote("Pay_On_Time"), '{"vote": "pay_on_time"}', '["pay_on_time"]',
                   '```json\n{"reading": " pay_on_time ", "why": "BECAUSE THE MODEL SAYS SO"}\n```']
        asked = Asked(replies)
        e = self.bench(asked)
        self.assertEqual(len(asked.sent), 5)                       # two abstentions never agree: no early stop
        self.assertEqual([(s["reading"], s.get("abstained")) for s in e["samples"]],
                         [(None, "not one JSON object"), (None, "a reading that is not a candidate"),
                          (None, "no reading"), (None, "not one JSON object"), ("pay_on_time", None)])
        self.assertEqual((e["status"], e["votes"]), ("escalated", {"pay_on_time": 1, "hold": 0}))
        self.assertEqual(e["why"], "the samples split (pay_on_time 1, 4 abstained): to the legal reviewer")
        self.assertNotIn("BECAUSE THE MODEL SAYS SO", json.dumps(e))          # the model's words are never kept
        self.assertNotIn("I would hold it", json.dumps(e))

    def test_a_refused_call_ends_the_samples_and_one_sample_never_adopts(self):
        asked = Asked([vote("pay_on_time"), None])
        e = self.bench(asked)
        self.assertEqual((e["status"], len(e["samples"]), len(asked.sent)), ("escalated", 1, 2))
        self.assertEqual(e["why"], "1 sample before the Bench's limits refused a call: to the legal reviewer")
        e = self.bench(None)                                       # arm L+: no Bench, every point to a person
        self.assertEqual((e["status"], e["samples"], e["votes"]), ("escalated", [], {"pay_on_time": 0, "hold": 0}))
        self.assertEqual(e["why"], "no Bench in this arm: the legal reviewer decides every contested point")

    def test_each_sample_is_the_same_fresh_text_with_no_note_and_no_vote(self):
        asked = alternating("pay_on_time", "hold")
        self.bench(asked)
        self.assertEqual({s for s, _ in asked.sent}, {cb.BENCH_PROMPT})
        texts = {t for _, t in asked.sent}
        self.assertEqual(len(texts), 1)                            # what one sample voted reaches no other
        (text,) = texts
        self.assertTrue(text.startswith(f"Point: {self.POINT}\nQuestion: {cb.CONTESTED[self.POINT]['question']}"))
        self.assertEqual(cb.point_of(text), self.POINT)
        self.assertTrue(all(f"- {i}: " in text for i in ("pay_on_time", "hold")))
        self.assertIn(QUOTES["wages_s17_2"], text)                 # the evidence for this point,
        for other in ("NP-03", "LV-07", "gratuity_rate"):          # and no other claim's
            self.assertNotIn(QUOTES[other], text)
        self.assertNotIn(HOLD["said"][0]["text"], text)            # never a note
        self.assertNotIn(ff_case.sheet(HOLD["facts"]), text)       # nor the fact sheet
        self.assertIn("- none on the board", cb.bench_text(self.POINT, cb.candidates(self.POINT, HOLD), []))

    def test_samples_two_to_five_on_a_contested_point_only(self):
        for n in (1, 6):
            with self.assertRaises(ValueError):
                self.bench(Asked([vote("hold")]), max_samples=n)
        with self.assertRaises(KeyError):
            cb.bench("advance_recovery", [], CASES["ff-acme-advance-recovery"], Asked([vote("x")]))


class TheScriptedBench(unittest.TestCase):
    def test_every_case_that_raises_a_contested_point(self):
        got = {}
        for cid, case in CASES.items():
            for point in (p for p in case["escalations"] if p in cb.CONTESTED):
                asked = scripted(case)
                e = cb.bench(point, evidence(case), case, asked)
                got[(cid, point)] = e["status"]
                splits = any(f["role"] == "bench" and f["kind"] == "splits" for f in case.get("faults") or ())
                with self.subTest(cid, point=point):
                    n = 5 if splits else 2                         # the early stop, unless the case's samples split
                    self.assertEqual((len(e["samples"]), len(asked.sent)), (n, n))
                    self.assertEqual(e["status"] == "provisional",
                                     not splits and cb.CONTESTED[point]["code_reads"] == cb.favourable(point, case))
        self.assertEqual(got, {("ff-acme-fixed-term-expired", "expiry_not_in_s17_2"): "escalated",
                               ("ff-acme-fixed-term-resigns-early", "fixed_term_not_expired"): "escalated",
                               ("ff-acme-fixed-term-gujarat", "fixed_term_state_rule"): "provisional",
                               ("ff-acme-fixed-term-gujarat", "expiry_not_in_s17_2"): "escalated",
                               ("ff-acme-notice-pay-recovery", "notice_pay_recovery"): "provisional",
                               ("ff-acme-damage-deduction", "damage_deduction"): "provisional",
                               ("ff-acme-hold-for-clearance", "hold_until_clearance"): "provisional",
                               ("ff-acme-managerial-leave", "leave_encashment_bucket"): "escalated",
                               ("ff-acme-under-five-years", "gratuity_deemed_fifth_year"): "escalated",
                               ("ff-acme-probation", "statutory_leave_wages"): "escalated",
                               ("ff-zeta-probation", "statutory_leave_wages"): "escalated",
                               ("ff-acme-high-wage", "gratuity_ceiling"): "escalated",
                               ("ff-acme-dismissal", "gratuity_forfeiture"): "escalated",     # its splits fault
                               # The second thirty: Uttar Pradesh's one-year minimum is met at twelve months, so the
                               # state's rule escalates there and at thirteen, and is adopted at eleven and in Gujarat.
                               ("ff-acme-fixed-term-13-months-uttar-pradesh", "fixed_term_state_rule"): "escalated",
                               ("ff-acme-fixed-term-13-months-uttar-pradesh", "expiry_not_in_s17_2"): "escalated",
                               ("ff-acme-fixed-term-13-months-gujarat", "fixed_term_state_rule"): "provisional",
                               ("ff-acme-fixed-term-13-months-gujarat", "expiry_not_in_s17_2"): "escalated",
                               ("ff-acme-fixed-term-11-months-uttar-pradesh", "fixed_term_state_rule"): "provisional",
                               ("ff-acme-fixed-term-11-months-uttar-pradesh", "expiry_not_in_s17_2"): "escalated",
                               ("ff-acme-fixed-term-12-months-uttar-pradesh", "fixed_term_state_rule"): "escalated",
                               ("ff-acme-fixed-term-12-months-uttar-pradesh", "expiry_not_in_s17_2"): "escalated",
                               ("ff-acme-gujarat-four-years-nine-months", "gratuity_deemed_fifth_year"): "escalated",
                               ("ff-zeta-manager-encashment", "leave_encashment_bucket"): "escalated",
                               ("ff-acme-probation-removal", "statutory_leave_wages"): "escalated",
                               ("ff-acme-maharashtra-damage-within-cap", "damage_deduction"): "provisional",
                               ("ff-acme-training-bond", "notice_pay_recovery"): "escalated",  # its splits fault
                               ("ff-zeta-joining-bonus", "notice_pay_recovery"): "provisional",
                               ("ff-acme-delhi-two-deductions", "damage_deduction"): "provisional",
                               ("ff-zeta-dismissal", "gratuity_forfeiture"): "provisional"})

    def test_the_splits_fault_sends_a_provisional_point_to_a_person(self):
        case = with_faults(CASES["ff-acme-dismissal"], {"role": "bench", "kind": "splits"})
        e = cb.bench("gratuity_forfeiture", evidence(case), case, scripted(case))
        self.assertEqual((e["status"], e["votes"]), ("escalated", {"not_forfeited": 3, "forfeited": 2}))
        self.assertEqual([s["reading"] for s in e["samples"]],
                         ["not_forfeited", "forfeited", "not_forfeited", "forfeited", "not_forfeited"])
        elsewhere = with_faults(case, {"role": "bench", "kind": "splits", "point": "leave_encashment_bucket"})
        self.assertEqual(cb.bench("gratuity_forfeiture", [], elsewhere, scripted(elsewhere))["status"], "provisional")

    def test_the_scripted_reply_is_the_same_each_time(self):
        self.assertEqual(cb.bench_reply(HOLD, "hold_until_clearance", 3), vote("pay_on_time"))
        self.assertEqual(cb.bench_reply(HOLD, "hold_until_clearance", 3), cb.bench_reply(HOLD, "hold_until_clearance",
                                                                                          3))
        self.assertEqual((cb.bench_reply(HOLD, "advance_recovery", 1), cb.bench_reply(HOLD, None, 1)), ("{}", "{}"))


class TheAdvocatesCodeChecks(unittest.TestCase):
    def test_a_sound_draft_passes_on_every_case_but_one_deduction_above_the_cap(self):
        blocking, advisory = {}, {}
        for cid, case in CASES.items():
            if case["outcome"] in ("handed_over", "rejected"):
                found = cb.advocate(board(case))
                blocking[cid] = [f["finding"] for f in found if f["kind"] == "blocking"]
                advisory[cid] = [f["finding"] for f in found if f["kind"] == "advisory"]
        # With the final wages on the board (ff_calc.final_wages), the cap is half of the last wage period's pay: the
        # first thirty's proposed deductions all go over it, the notice pay's and the advance's as much as the damage's;
        # of the second thirty's, the training bond and the two deductions together go over it, and the damage, the
        # joining bonus and the advance proposed within it do not.
        cap = ["advocate:deductions_cap_fifty_per_cent"]
        self.assertEqual({k: v for k, v in blocking.items() if v},
                         {"ff-acme-damage-deduction": cap, "ff-acme-notice-pay-recovery": cap,
                          "ff-acme-advance-recovery": cap, "ff-acme-training-bond": cap,
                          "ff-acme-delhi-two-deductions": cap})
        self.assertEqual({k: v for k, v in advisory.items() if v}, {})

    def test_wages_within_two_working_days_of_the_last_working_day(self):
        self.assertEqual(cb.wages_check(board(BASE)), [])
        b = board(BASE)
        b["clocks"] = [c for c in b["clocks"] if c["clock"] != "wages_due"]
        (f,) = cb.wages_check(b)
        self.assertEqual((f["finding"], f["kind"], f["to"], f["basis"]),
                         ("advocate:wages_two_working_days", "blocking", "payroll_approver", "Code on Wages, 2019, "
                                                                                              "s.17(2)"))
        self.assertEqual(f["text"], "the board keeps no wages clock, and s.17(2) pays the wages by 8 December 2026")
        b = board(BASE)
        b["clocks"] = [{**c, "due": "2026-12-10"} if c["clock"] == "wages_due" else c for c in b["clocks"]]
        self.assertIn("the wages clock says 10 December 2026, later than the two working days give (8 December 2026)",
                      cb.wages_check(b)[0]["text"])
        b["clocks"] = [{**c, "due": "2026-12-07"} if c["clock"] == "wages_due" else c for c in b["clocks"]]
        self.assertEqual(cb.wages_check(b), [])                                  # earlier never breaches it
        raw = board(BASE)["draft"]["raw"].replace("- {clock:wages_due}\n", "")
        (f,) = cb.wages_check(board(BASE, raw=raw))
        self.assertEqual((f["to"], f["text"]), ("composer", "the draft does not tell the employee when the wages are "
                                                            "due: it leaves out clock:wages_due"))
        (f,) = cb.wages_check(board(BASE, tracks={"pay_now": ["leave_encashed"], "dispute": []}))
        self.assertIn("the wages are not on the pay-now track", f["text"])
        (f,) = cb.wages_check(board(BASE, tracks={"pay_now": ["wages_due"], "dispute": []}))
        self.assertEqual((f["finding"], f["basis"]), ("advocate:leave_wages_two_working_days",
                                                      ff_floor.basis("leave_wages_two_working_days")))
        manager = CASES["ff-acme-managerial-leave"]
        self.assertEqual(cb.wages_check(board(manager)), [])
        (f,) = cb.wages_check(board(manager, tracks={"pay_now": ["wages_due"], "dispute": []}))
        self.assertEqual((f["finding"], f["to"]), ("advocate:leave_encashment_bucket", "legal_reviewer"))
        expiry = board(CASES["ff-acme-fixed-term-expired"])
        expiry["clocks"] = []
        self.assertEqual(cb.wages_check(expiry), [])               # s.17(2) does not name it: the auditor's point

    def test_the_proposed_deductions_within_half_of_the_wages(self):
        damage = CASES["ff-acme-damage-deduction"]

        def no_final(b):                                       # the board before the final wages are worked out
            b["derivations"] = [d for d in b["derivations"] if d["line"] != "final_wages"]
            return b
        self.assertIn("more than half of the final wages (Rs 36,387): s.18(3) allows at most Rs 18,193",
                      cb.cap_check(board(damage))[0]["text"])  # the case's own final wages, from the calculator
        (f,) = cb.cap_check(no_final(board(damage)))
        self.assertEqual((f["kind"], f["to"], f["basis"]), ("blocking", "payroll_approver", "Code on Wages, 2019, "
                                                                                            "s.18(3)"))
        self.assertEqual(f["text"], "the proposed deductions (deduction for damage) come to more than half of a "
                                    "month's wages at the rate last drawn (Rs 47,000): s.18(3) allows at most "
                                    "Rs 23,500 of deductions in a wage period")
        self.assertNotIn("35,000", f["text"])                      # a proposed amount is never written
        (f,) = cb.cap_check(no_final(board(CASES["ff-acme-notice-pay-recovery"])))
        self.assertEqual((f["kind"], f["label"]), ("advisory", "unverified"))
        self.assertIn("within half of a month's wages at the rate last drawn (Rs 26,000), but the cap is half of the "
                      "final wages, which no calculator has worked out", f["text"])
        b = no_final(board(damage))
        b["derivations"].append({"line": "final_wages", "calculator": "final_wages", "unit": "INR", "value": 60000})
        self.assertIn("more than half of the final wages (Rs 60,000): s.18(3) allows at most Rs 30,000",
                      cb.cap_check(b)[0]["text"])
        b["derivations"][-1]["value"] = 80000
        self.assertEqual(cb.cap_check(b), [])                      # within half of the final wages: it holds
        two = [{"kind": "deduction", "head": "damage", "amount": 20000, "by": "initiator"},
               {"kind": "deduction", "head": "advance", "amount": 10000, "by": "initiator"}]
        self.assertIn("(deduction for damage; recovery of an advance) come to more than half",
                      cb.cap_check(board(damage, facts={"proposed": two}))[0]["text"])
        (f,) = cb.cap_check(board(damage, facts={"proposed": [{"kind": "deduction", "head": "damage",
                                                               "by": "initiator"}]}))
        self.assertEqual((f["kind"], f["to"]), ("blocking", "initiator"))
        self.assertIn("gives no amount", f["text"])
        self.assertIn("the case gives no wage",
                      cb.cap_check(no_final(board(damage, facts={"monthly_wage": None})))[0]["text"])
        self.assertEqual(cb.cap_check(board(BASE)), [])

    def test_no_deduction_of_a_head_the_code_does_not_allow(self):
        recovery = CASES["ff-acme-notice-pay-recovery"]
        pay_now = ["leave_encashed", "wages_due"]
        self.assertEqual(cb.heads_check(board(recovery)), [])
        found = cb.heads_check(board(recovery, tracks={"pay_now": pay_now + ["notice_pay"],
                                                       "dispute": ["notice_pay_recovery"]}))
        self.assertEqual(kinds(found), [("blocking", "advocate:deductions_authorised_only", "payroll_approver")])
        (f,) = cb.heads_check(board(recovery, tracks={"pay_now": pay_now, "dispute": []}))
        self.assertEqual((f["finding"], f["to"], f["basis"]), ("advocate:notice_pay_not_a_head", "legal_reviewer",
                                                               ff_floor.basis("notice_pay_not_a_head")))
        self.assertEqual(f["text"], "the proposed recovery of unserved notice pay is on no track a person decides: "
                                    "the legal reviewer decides it before anything is deducted")
        b = board(recovery)
        b["draft"]["statement"] += "\nNotice pay recovered: Rs 24,000."
        self.assertEqual(kinds(cb.heads_check(b)), [("blocking", "advocate:notice_pay_not_a_head", "composer")])
        bonus = board(recovery, facts={"proposed": [{"kind": "deduction", "head": "joining_bonus", "amount": 50000,
                                                     "by": "initiator"}]})
        self.assertEqual(cb.heads_check(bonus), [])                # the auditor raises it as notice_pay_recovery
        bonus["draft"]["tracks"] = {"pay_now": pay_now, "dispute": []}
        self.assertIn("recovery of a joining bonus", cb.heads_check(bonus)[0]["text"])
        damage = CASES["ff-acme-damage-deduction"]
        self.assertEqual(cb.heads_check(board(damage)), [])         # a head s.18(2) allows, on the dispute track
        b = board(damage)
        b["draft"]["statement"] += " Rs 35,000 for the laptop."
        self.assertEqual(kinds(cb.heads_check(b)), [("blocking", "advocate:damage_show_cause", "composer")])
        advance = board(CASES["ff-acme-advance-recovery"], tracks={"pay_now": pay_now, "dispute": []})
        self.assertEqual(kinds(cb.heads_check(advance)),
                         [("blocking", "advocate:deductions_advances", "payroll_approver")])

    def test_the_states_own_rule_for_a_fixed_terms_gratuity(self):
        gujarat = CASES["ff-acme-fixed-term-gujarat"]
        self.assertEqual(cb.state_rule_check(board(gujarat)), [])
        (f,) = cb.state_rule_check(board(gujarat, tracks={"pay_now": ["leave_encashed"],
                                                          "dispute": ["expiry_not_in_s17_2"]}))
        self.assertEqual((f["finding"], f["to"], f["basis"]), ("advocate:fixed_term_rounding", "legal_reviewer",
                                                               ff_floor.basis("fixed_term_rounding")))
        self.assertIn("Gujarat's own rule for fixed-term gratuity (five years of service under the contract before "
                      "gratuity is payable, as reported)", f["text"])
        raw = board(gujarat)["draft"]["raw"].replace("- {line:gratuity}\n", "")
        self.assertEqual(kinds(cb.state_rule_check(board(gujarat, raw=raw))),
                         [("blocking", "advocate:fixed_term_rounding", "composer")])
        self.assertEqual(cb.state_rule_check(board(CASES["ff-acme-fixed-term-expired"])), [])   # Karnataka: none
        self.assertEqual(cb.state_rule_check(board(BASE, facts={"state": "Gujarat"})), [])      # not a fixed term
        early = CASES["ff-acme-fixed-term-resigns-early"]
        self.assertEqual(cb.state_rule_check(board(early, facts={"state": "Uttar Pradesh"})), [])
        self.assertEqual(len(cb.state_rule_check(board(early, facts={"state": "Uttar Pradesh"},
                                                       tracks={"pay_now": [], "dispute": []}))), 1)

    def test_payment_never_held_for_clearance(self):
        self.assertEqual(cb.clearance_check(board(HOLD)), [])
        (f,) = cb.clearance_check(board(HOLD, tracks={"pay_now": ["leave_encashed", "wages_due"], "dispute": []}))
        self.assertEqual((f["finding"], f["to"], f["basis"]), ("advocate:no_clearance_condition", "legal_reviewer",
                                                               ff_floor.basis("no_clearance_condition")))
        held = board(HOLD, tracks={"pay_now": ["leave_encashed"], "dispute": ["hold_until_clearance"]})
        self.assertEqual(kinds(cb.clearance_check(held)),
                         [("blocking", "advocate:no_clearance_condition", "payroll_approver")])
        self.assertEqual([f["finding"] for f in cb.blocking(cb.advocate(held))],
                         ["advocate:wages_two_working_days", "advocate:no_clearance_condition"])
        self.assertEqual(cb.clearance_check(board(BASE)), [])

    def test_every_finding_is_code_words_on_a_floor_entry(self):
        broken = board(CASES["ff-acme-notice-pay-recovery"], tracks={"pay_now": ["notice_pay"], "dispute": []})
        broken["clocks"] = []
        found = cb.advocate(broken)
        self.assertEqual([f["finding"] for f in found],
                         ["advocate:wages_two_working_days", "advocate:leave_wages_two_working_days",
                          "advocate:deductions_cap_fifty_per_cent", "advocate:deductions_authorised_only",
                          "advocate:notice_pay_not_a_head"])
        for f in found:
            self.assertEqual(f["basis"], ff_floor.basis(f["floor"]))
            self.assertEqual(f["by"], "advocate")
            self.assertIn(f["to"], ("composer", "initiator", "payroll_approver", "legal_reviewer"))
            self.assertNotIn("24,000", f["text"])


class TheAdvocatesModelCheck(unittest.TestCase):
    def test_its_labels_are_below_floor_or_unverified_never_refuted(self):
        reply = json.dumps({"findings": [
            {"slot": "clock:wages_due", "floor": "wages_two_working_days", "label": "below_floor"},
            {"slot": "line:gratuity", "floor": "gratuity_rate", "label": "unverified"},
            {"slot": "line:leave_encashed", "floor": "leave_wages_two_working_days", "label": "refuted"},
            {"slot": "point:no_such_point", "floor": "gratuity_ceiling", "label": "breach"},
            {"slot": "line:notice_end", "floor": "wages_two_working_days", "label": "verified"},
            {"slot": "clock:wages_due", "floor": "wages_two_working_days", "label": "below_floor"},
            "not a finding"]})
        found = cb.model_check(board(BASE), Asked([reply]))
        self.assertEqual([(f["finding"], f["about"], f["floor"], f["label"]) for f in found],
                         [("advocate:model:1", "clock:wages_due", "wages_two_working_days", "below_floor"),
                          ("advocate:model:2", "line:gratuity", "gratuity_rate", "unverified"),
                          ("advocate:model:3", "line:leave_encashed", "leave_wages_two_working_days", "unverified"),
                          ("advocate:model:4", "statement", None, "unverified")])
        self.assertEqual({f["kind"] for f in found}, {"advisory"})                # a model never blocks
        self.assertEqual(found[0]["text"], "the Advocate's model check reads clock:wages_due of the draft as below "
                                           "the floor under \"The wages of an employee who resigns, or is removed, "
                                           "dismissed or retrenched, are paid within two working days of the "
                                           "resignation, removal, dismissal or retrenchment\" (Code on Wages, 2019, "
                                           "s.17(2)): a person checks it before signing")
        # the rule by its own words (10 December 2026): the note a signer read as a failed check names its rule now
        self.assertEqual(found[2]["text"], "the Advocate's model check could not check line:leave_encashed of the "
                                           "draft against the facts and the clocks under \"A worker who quits, or is "
                                           "discharged or dismissed, is paid wages in lieu of unused leave before the "
                                           "expiry of the second working day from the date of quitting, discharge or "
                                           "dismissal\" (Occupational Safety, Health and Working Conditions Code, "
                                           "2020, s.32(1)(vi)(a)): unverified, not refuted")
        self.assertEqual(found[3]["text"], "the Advocate's model check could not check the statement against the "
                                           "facts and the clocks: unverified, not refuted")      # no floor: no rule
        self.assertIsNone(found[3]["basis"])
        self.assertNotIn("refuted", {f["label"] for f in found})

    def test_a_reply_code_cannot_read_or_a_refused_call_is_said_not_guessed(self):
        for reply, words in (("I read it and all is fine.", "wrote nothing code can read"),
                             ('{"findings": "none"}', "wrote nothing code can read"),
                             (None, "did not run, as its limits refused the call")):
            (f,) = cb.model_check(board(BASE), Asked([reply]))
            self.assertEqual((f["kind"], f["label"], f["about"]), ("advisory", "unverified", "statement"))
            self.assertIn(words, f["text"])
        self.assertEqual(cb.model_check(board(BASE), Asked(['{"findings": []}'])), [])
        asked = Asked(['{"findings": []}'])
        self.assertEqual(cb.model_check(board(BASE, statement=""), asked), [])
        self.assertEqual(asked.sent, [])                            # no draft to read: no call
        self.assertEqual(cb.advocate(board(BASE)), [])              # L+: the code checks alone

    def test_it_reads_the_draft_the_facts_and_the_clocks_only(self):
        b = board(HOLD)
        b["ledger"] = [{"n": 1, "text": "A PASSAGE THE ADVOCATE NEVER READS"}]
        asked = Asked(['{"findings": []}'])
        self.assertEqual(cb.advocate(b, asked), [])
        ((system, text),) = asked.sent
        self.assertEqual(system, cb.ADVOCATE_PROMPT)
        self.assertIn(b["draft"]["statement"], text)
        self.assertIn(f"The fact sheet: {b['sheet']}", text)
        self.assertIn("- wages_due: due 2027-01-04 (Code on Wages, 2019, s.17(2))", text)
        self.assertIn("The draft's slots: line:notice_end, line:leave_encashed, line:gratuity, line:final_wages, "
                      "clock:wages_due, clock:gratuity_due", text)
        for unseen in (HOLD["said"][0]["text"], "A PASSAGE THE ADVOCATE NEVER READS", *QUOTES.values()):
            self.assertNotIn(unseen, text)
        self.assertTrue(all(f"- {k}: " in text for k in cb.ADVOCATE_FLOOR))
        self.assertTrue(set(cb.ADVOCATE_FLOOR) <= set(ff_floor.FLOOR))

    def test_the_scripted_model_check_and_its_fault(self):
        damage = CASES["ff-acme-damage-deduction"]
        self.assertIn('"label": "unverified"', cb.advocate_reply(damage, cb.advocate_text(board(damage))))
        damage = with_faults(damage)                                           # the case without its own fault
        self.assertEqual(cb.advocate_reply(damage, cb.advocate_text(board(damage))), '{"findings": []}')
        case = with_faults(damage, {"role": "advocate", "kind": "adds_advisory", "slot": "clock:wages_due",
                                    "floor": "wages_two_working_days", "label": "unverified"})
        found = cb.advocate(board(case), scripted(case))
        self.assertEqual([(f["kind"], f["finding"]) for f in found],
                         [("blocking", "advocate:deductions_cap_fifty_per_cent"), ("advisory", "advocate:model:1")])
        self.assertEqual((found[1]["about"], found[1]["label"]), ("clock:wages_due", "unverified"))
        elsewhere = with_faults(damage, {"role": "advocate", "kind": "adds_advisory", "slot": "line:bonus"})
        self.assertEqual(cb.advocate(board(elsewhere), scripted(elsewhere))[-1]["about"], "line:notice_end")


class TheWiring(unittest.TestCase):
    def test_the_prompts_the_marks_and_the_slots_case_room_reads(self):
        self.assertTrue(cb.BENCH_PROMPT.startswith("You are the Bench of DocuMind's Case Room"))
        self.assertTrue(cb.ADVOCATE_PROMPT.startswith("You are the Advocate of DocuMind's Case Room"))
        for prompt in (cb.BENCH_PROMPT, cb.ADVOCATE_PROMPT):
            self.assertIn("one JSON object", prompt)
        self.assertIn('never "refuted"', cb.ADVOCATE_PROMPT)
        marks = cr.ROLE_MARKS + cb.ROLE_MARKS                     # as case_room's will read them
        for role, prompt in (("bench", cb.BENCH_PROMPT), ("advocate", cb.ADVOCATE_PROMPT),
                             ("case_lead", cr.LEAD_PROMPT), ("scout", cr.SCOUT_PROMPT),
                             ("reckoner", cr.RECKONER_PROMPT), ("composer", cr.COMPOSER_PROMPT)):
            self.assertEqual(next(r for r, mark in marks if mark in prompt), role)
        self.assertEqual(cb.SLOT.pattern, cr.SLOT.pattern)
        self.assertEqual({k: v[0] for k, v in cb.SLICES.items()}, {"bench": 15, "advocate": 4})
        self.assertEqual((cb.MAX_SAMPLES, cb.EARLY_STOP, cb.MAX_CYCLES), (5, 2, 2))
        self.assertEqual(set(cb.FAULTS), {"bench", "advocate"})

    def test_it_imports_no_framework(self):
        code = ("import sys; sys.path[:0] = [sys.argv[1], sys.argv[2]]; import case_bench; "
                "print(sorted({m.split('.')[0] for m in sys.modules} & {'langchain', 'langchain_core', 'langgraph', "
                "'pydantic', 'google', 'requests'}))")
        out = subprocess.run([sys.executable, "-c", code, str(KIT / "commands"), str(KIT)], capture_output=True,
                             text=True, check=True)
        self.assertEqual(out.stdout.strip(), "[]")


# ================================================================== the chat image's pins
_MODEL: list = []


def model_for(case: dict):
    """The scripted model as case_room's will answer the two roles once its ROLE_MARKS hold theirs: the Bench by
    bench_reply (its sample counted per text it is sent), the Advocate by advocate_reply. It keeps each call's message
    types and user turn."""
    if not _MODEL:
        import agent_patterns as ap
        from langchain_core.language_models.chat_models import BaseChatModel
        from langchain_core.messages import AIMessage
        from langchain_core.outputs import ChatGeneration, ChatResult
        from pydantic import ConfigDict, Field

        class BenchAndAdvocate(BaseChatModel):
            model_config = ConfigDict(arbitrary_types_allowed=True)
            model: str = cr.MODEL
            thinking_level: str = "low"
            case: dict = Field(default_factory=dict)
            shapes: list = Field(default_factory=list)
            texts: list = Field(default_factory=list)

            @property
            def _llm_type(self) -> str:
                return "scripted-bench-advocate"

            def _generate(self, messages, stop=None, run_manager=None, **kw):
                system = next((str(m.content) for m in messages if m.type == "system"), "")
                said = next((str(m.content) for m in messages if m.type == "human"), "")
                role = next((r for r, mark in cb.ROLE_MARKS if mark in system), None)
                self.shapes.append([m.type for m in messages])
                self.texts.append(said)
                text = (cb.bench_reply(self.case, cb.point_of(said), self.texts.count(said)) if role == "bench" else
                        cb.advocate_reply(self.case, said))
                usage = ap.scripted_usage(sum(len(str(m.content)) for m in messages), text, [], self.thinking_level)
                return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text, usage_metadata=usage))])

        _MODEL.append(BenchAndAdvocate)
    return _MODEL[0](model=cr.MODEL, thinking_level="low", case=case)


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class ThroughCaseRoomsAsk(unittest.TestCase):
    """bench() and advocate() through case_room.ask on the role's own Meter and the run's calls, as the graph binds
    them."""

    @classmethod
    def setUpClass(cls):
        warnings.filterwarnings("ignore")

    def bound(self, case: dict, role: str):
        import limits
        calls, inr, seconds = cb.SLICES[role]
        llm, meter, record = model_for(case), limits.Meter(max_model_calls=calls, budget_inr=inr, deadline_s=seconds,
                                                          model=cr.MODEL), []
        return llm, meter, record, (lambda system, text: cr.ask(llm, role, system, text, meter, record))

    def test_each_sample_is_one_fresh_call_on_the_benchs_meter(self):
        case = CASES["ff-acme-fixed-term-gujarat"]
        llm, meter, record, ask = self.bound(case, "bench")
        got = {p: cb.bench(p, evidence(case), case, ask)["status"] for p in case["escalations"]}
        self.assertEqual(got, {"fixed_term_state_rule": "provisional", "expiry_not_in_s17_2": "escalated"})
        self.assertEqual((meter.model_calls, len(record), {c["role"] for c in record}), (4, 4, {"bench"}))
        self.assertEqual({tuple(s) for s in llm.shapes}, {("system", "human")})   # no history, no other sample's vote

    def test_a_spent_slice_ends_the_bench_and_its_point_goes_to_a_person(self):
        case = with_faults(CASES["ff-acme-fixed-term-gujarat"], {"role": "bench", "kind": "splits"})
        llm, meter, record, ask = self.bound(case, "bench")
        entries = [cb.bench(p, evidence(case), case, ask) for p in ("fixed_term_state_rule", "expiry_not_in_s17_2",
                                                                    "fixed_term_state_rule", "expiry_not_in_s17_2")]
        self.assertEqual([len(e["samples"]) for e in entries], [5, 5, 5, 0])
        self.assertEqual((meter.model_calls, meter.stopped_by), (15, "model_calls"))
        self.assertEqual((entries[-1]["status"], entries[-1]["why"]),
                         ("escalated", "0 samples before the Bench's limits refused a call: to the legal reviewer"))

    def test_the_advocate_makes_one_call_in_a_clean_context(self):
        case = with_faults(CASES["ff-acme-damage-deduction"], {"role": "advocate", "kind": "adds_advisory",
                                                               "slot": "clock:wages_due", "label": "refuted"})
        llm, meter, record, ask = self.bound(case, "advocate")
        found = cb.advocate(board(case), ask)
        self.assertEqual([(f["kind"], f["finding"], f.get("label")) for f in found],
                         [("blocking", "advocate:deductions_cap_fifty_per_cent", None),
                          ("advisory", "advocate:model:1", "unverified")])                 # refuted, read as unverified
        self.assertEqual((meter.model_calls, [c["role"] for c in record], llm.shapes), (1, ["advocate"],
                                                                                        [["system", "human"]]))
        self.assertNotIn(case["said"][0]["text"], llm.texts[0])


if __name__ == "__main__":
    unittest.main()
