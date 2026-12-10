"""The Case Room (Phase 1, after Module 10): one full and final case carried by a team of agents on a typed board,
commands/case_room.py, and its bench, evals/case_eval.py's runs, scores and pairs.

    python -m unittest commands/tests/test_case_room.py -v           # from deploy/
    make case-tests                                                    # the same, in ~/graph-venv with the chat pins

The first half needs the standard library only and runs in CI's shared interpreter: the roster and who writes each
zone; the treasurer's slices and the budget they never pass; check_plan() refusing a plan before any scout runs; the
registrar's rules on evidence (another tenant's passage, a class the role does not read, a passage that does not hold
the claim, a quote not written in it), on derivations (a figure no calculator returned, an argument that is not its
fact, a figure the calculator does not return again, a Code's calculator with no Code on the board), on the draft (a
digit outside a slot, a slot the board does not hold) and on a sign-off (the opener's own, another tenant's, a
rejection with no reason); the front door; the clocks a paused case keeps; the auditor's statuses, points and findings;
the slots and the draft check; the bench's scoring on hand-made records; the live mode's prompts (a scout told in words
what each find is, and what the registrar refused of its last reply), a passage's number written as text, a lane's PDF
text read as the corpus writes it, and --live refused without the lane's settings; the make targets, the .PHONY
entries, the 888 lines, both CI lines and the UNOWNED.md rows.

The second half runs the three arms on the scripted model over the kit's own corpus and needs the chat image's pins
(pip install -r services/chat/requirements.txt): the baseline case through the swarm with its scouts side by side
(asserted with a barrier, not wall time), the sign-off paused and resumed; each fault struck in each arm; four eyes; a
rejection; a withdrawal; the gate's pause with no model call and its clocks kept; a refused opener; a company with no
document; a missing fact never filled by a derived date; a budget that stops a case whole; a refused quote's scout sent
again and told why; a composer's digit refused, the composer told why, and the lock; a seat's pause traced as no
error, its request kept off the span, on OpenTelemetry's own SDK; and evals/case_eval.py --offline, --replay and --compare. Without the pins that
half is skipped and says so; with DOCUMIND_REQUIRE_LIBS=1, as CI's chat-pins steps set it, a missing pin is an error.

No test calls a model or a cloud API.
"""
from __future__ import annotations

import copy
import importlib.util
import io
import json
import logging
import os
import sys
import tempfile
import threading
import unittest
import warnings
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[2]
for p in (str(KIT / "commands"), str(KIT / "services/chat"), str(KIT / "evals"), str(KIT)):
    if p not in sys.path:
        sys.path.insert(0, p)
import case_room as cr  # noqa: E402 - the standard library and shared/ only, at import
from shared import desk_calc, ff_calc, ff_case  # noqa: E402

FRAMEWORKS = all(importlib.util.find_spec(m) for m in ("langchain", "langgraph", "langchain_google_genai"))
REQUIRE = os.environ.get("DOCUMIND_REQUIRE_LIBS") == "1"
PINS = "needs the chat image's pins: pip install -r services/chat/requirements.txt"
CASES = {c["id"]: c for c in cr.load_cases()}
BASE = CASES["ff-acme-e3-baseline"]


def load(name):
    spec = importlib.util.spec_from_file_location(f"{name}_for_case_room", KIT / "evals" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ce = load("case_eval")


def read(*parts) -> str:
    return KIT.joinpath(*parts).read_text(encoding="utf-8")


def chunk(code: str, tenant: str = "acme") -> dict:
    """A tenant's handbook clause as the lane's chunk, as a ledger passage (source_uri names the tenant's folder)."""
    c = ce.ae.clause_chunk(tenant, code)
    name = c["source_uri"].rsplit("/", 1)[-1]
    return {"chunk_id": c["chunk_id"], "source_uri": f"gs://documind-ai-YOUR-ID-uploads/{tenant}/{name}",
            "doc_type": "policy", "section": c["section"], "text": c["text"]}


def code_passage(rule: str, tenant: str = "acme") -> dict:
    """A Code's passage holding a rule's own words, as the statute scout finds one."""
    r = desk_calc.RULES[rule]
    stem = r["file"].rsplit("/", 1)[-1].replace(".md", ".pdf")
    return {"chunk_id": f"{rule}-chunk", "source_uri": f"gs://documind-ai-YOUR-ID-uploads/{tenant}/{stem}",
            "doc_type": "statute", "section": None, "text": r["quote"]}


def numbered(*passages) -> list[dict]:
    return [{**p, "n": i} for i, p in enumerate(passages, 1)]


def calc(name, **args) -> dict:
    module = desk_calc if name in desk_calc.CALCULATORS else ff_calc          # the Case Room's own (Phase 2)
    return {**module.calculate(name, **args), "args": args}


# ================================================================== the standard-library half
class TheRoster(unittest.TestCase):
    def test_each_zone_has_its_one_kind_of_writer(self):
        self.assertEqual(cr.WRITERS["plan"], {"case_lead"})
        self.assertEqual(cr.WRITERS["evidence"], {"handbook_scout", "statute_scout", "agent"})
        self.assertEqual(cr.WRITERS["derivations"], {"reckoner", "agent"})
        self.assertEqual(cr.WRITERS["draft"], {"composer", "code"})
        self.assertEqual(cr.WRITERS["decisions"], {"seat:initiator", "seat:legal_reviewer",
                                                   "seat:payroll_approver"})          # people only
        self.assertEqual(cr.WRITERS["points"], {"auditor"})
        model = {r.name for r in cr.ROLES.values() if r.kind == "model"}
        self.assertEqual(model, {"case_lead", "handbook_scout", "statute_scout", "reckoner", "composer", "agent",
                                 "bench", "advocate", "archivist"})
        self.assertEqual(cr.WRITERS["inventory"], {"archivist"})
        self.assertEqual(cr.WRITERS["interpretations"], {"bench", "seat:legal_reviewer"})
        self.assertEqual(cr.WRITERS["advocacy"], {"advocate"})
        self.assertFalse(any(cr.WRITERS[z] & model for z in ("decisions", "points", "findings", "clocks", "events")))

    def test_the_budget_holds_every_slice_with_a_second_dispatch(self):
        self.assertEqual(cr.BUDGET, {"calls": 80, "inr": 40.0, "seconds": 900.0})
        self.assertEqual(cr.SLICES["agent"], (12, 5.0, 100.0))           # the chat service's own turn
        self.assertIsNone(cr.check_plan(cr.template_plan(BASE), BASE))

    def test_the_treasurer_grants_slices_until_the_budget_and_no_further(self):
        t = cr.Treasurer({"calls": 30, "inr": 20.0, "seconds": 300.0})
        self.assertEqual(t.grant("reckoner").max_model_calls, 10)        # 20 with its retry, the report's split
        self.assertEqual(t.grant("composer").budget_inr, 1.5)
        self.assertEqual(t.grant("case_lead").max_model_calls, 12)
        self.assertIsNone(t.grant("bench"))                              # 10 + 3 + 12 + 15 calls pass 30
        spent = t.spent()
        self.assertEqual((spent["granted"]["calls"], spent["refused"]), (25, ["bench"]))


class ThePlan(unittest.TestCase):
    def plan(self, case=BASE):
        return copy.deepcopy(cr.template_plan(case))

    def test_the_template_for_these_facts(self):
        steps = self.plan()["steps"]
        self.assertEqual([s["step"] for s in steps], ["scout", "scout", "reckon", "audit", "compose", "sign_off",
                                                      "hand_over"])
        self.assertEqual(steps[0], {"step": "scout", "role": "handbook_scout", "find": ["NP-03", "LV-07"]})
        self.assertEqual(steps[1], {"step": "scout", "role": "statute_scout", "find": ["gratuity_rate", "wages_s17_2"]})
        self.assertEqual(steps[2]["lines"], ["notice_end", "leave_encashed", "gratuity", "final_wages", "wages_due",
                                             "gratuity_due"])
        probation = cr.template_plan(CASES["ff-acme-probation"])["steps"][0]["find"]
        self.assertEqual(probation, ["PB-02", "LV-07"])
        no_wage = cr.template_plan(CASES["ff-acme-missing-wage"])["steps"][2]["lines"]
        self.assertNotIn("gratuity", no_wage)                              # a line whose fact is absent is not worked

    def test_a_plan_is_refused_before_any_scout_runs(self):
        cases = {"not one object": (None, "the plan is not one JSON object with a list of steps")}
        p = self.plan()
        p["steps"].insert(5, {"step": "call_employee"})
        cases["an unknown step"] = (p, "step 'call_employee' is not one of the template's")
        p = self.plan()
        p["steps"][0]["find"] = ["NP-03"]
        cases["a dropped clause"] = (p, "the handbook_scout is sent for ['NP-03'], and the template's lines rest on")
        p = self.plan()
        p["steps"] = [{"step": "scout", "role": "handbook_scout", "find": ["NP-03"]}] * 5 + p["steps"][2:]
        cases["five scouts"] = (p, "5 scouts at once; at most 4")
        p = self.plan()
        p["steps"][2]["lines"] = ["notice_end"]
        cases["a dropped line"] = (p, "the reckoner is sent for ['notice_end']")
        p = self.plan()
        p["steps"][0]["role"] = "agent"
        cases["the agent as a scout"] = (p, "a scout is the handbook_scout or the statute_scout, not 'agent'")
        p = self.plan()
        p["steps"][3], p["steps"][4] = p["steps"][4], p["steps"][3]
        cases["compose before audit"] = (p, "the steps after the scouts are")
        for what, (plan, why) in cases.items():
            with self.subTest(what):
                self.assertIn(why, cr.check_plan(plan, BASE) or "")

    def test_the_lead_reads_the_cases_shape_and_no_figure(self):
        text = cr.lead_text(BASE)
        self.assertNotIn("52", text.split("The approved template")[0])
        self.assertIn('"event": "resignation"', text)
        self.assertEqual(cr.read_plan('Here: {"steps": [1]} done'), {"steps": [1]})
        self.assertIsNone(cr.read_plan("no plan"))


class TheRegistrar(unittest.TestCase):
    def test_evidence(self):
        np03, lv07 = chunk("NP-03"), chunk("LV-07")
        good = {"claim": "NP-03", "passage": np03,
                "quote": "A confirmed employee at grade E3 or above serves a notice period of 60 days."}
        self.assertIsNone(cr.refuse_evidence("handbook_scout", good, "acme"))
        self.assertEqual(cr.refuse_evidence("handbook_scout", {**good, "passage": chunk("NP-03", "zeta")}, "acme"),
                         "its passage is zeta's, and the case is acme's")
        self.assertEqual(cr.refuse_evidence("statute_scout", good, "acme"),
                         "a policy passage is not one the statute_scout reads")
        self.assertEqual(cr.refuse_evidence("handbook_scout", {**good, "passage": lv07}, "acme"),
                         "its passage does not hold NP-03")
        self.assertEqual(cr.refuse_evidence("handbook_scout", {**good, "quote": "a notice period of 90 days"}, "acme"),
                         "its quote is not written in its passage")
        self.assertEqual(cr.refuse_evidence("reckoner", good, "acme"), "reckoner does not write evidence")
        rule = {"claim": "wages_s17_2", "quote": "paid within two working days", "passage": code_passage("wages_s17_2")}
        self.assertIsNone(cr.refuse_evidence("statute_scout", rule, "acme"))
        repealed = {**code_passage("gratuity_rate"),
                    "source_uri": "gs://x-uploads/acme/payment_of_gratuity_act_1972.pdf"}
        self.assertEqual(cr.refuse_evidence("statute_scout", {"claim": "gratuity_rate", "quote": "fifteen days' wages",
                                                              "passage": repealed}, "acme"),
                         "its passage does not hold gratuity_rate")        # the repealed Act is not the Code

    def test_derivations(self):
        facts, sheet = BASE["facts"], ff_case.sheet(BASE["facts"])
        ledger = numbered(chunk("NP-03"), chunk("LV-07"), code_passage("gratuity_rate"))
        notice = {"line": "notice_end", **calc("notice_end", ack_date="2026-10-05", days=60)}
        self.assertIsNone(cr.refuse_derivation("reckoner", notice, facts, sheet, ledger))
        self.assertEqual(cr.refuse_derivation("composer", notice, facts, sheet, ledger),
                         "composer does not write derivations")
        self.assertEqual(cr.refuse_derivation("reckoner", {"line": "gratuity", "calculator": "gratuity_estimate",
                                                           "value": 240000}, facts, sheet, ledger),
                         "a figure for gratuity that no calculator returned")
        grat = {"line": "gratuity", **calc("gratuity_estimate", monthly_wage=52000, years=7, months=8)}
        self.assertIsNone(cr.refuse_derivation("reckoner", grat, facts, sheet, ledger))
        self.assertEqual(cr.refuse_derivation("reckoner", {**grat, "args": {**grat["args"], "years": 50}}, facts, sheet,
                                              ledger), "years = 50 is not the case's service_years (7)")
        self.assertEqual(cr.refuse_derivation("reckoner", {**grat, "value": 250000}, facts, sheet, ledger),
                         "gratuity_estimate returns 240000, not 250000")
        self.assertIn("which no passage on the board holds",
                      cr.refuse_derivation("reckoner", grat, facts, sheet, ledger[:2]))
        cap100 = {"line": "leave_encashed", **calc("encashable_days", balance=50, cap=100)}
        self.assertIn("cap = 100 is not written in LV-07",
                      cr.refuse_derivation("reckoner", cap100, facts, sheet, ledger))
        self.assertEqual(cr.refuse_derivation("reckoner", {**notice, "calculator": "accrued_leave"}, facts, sheet,
                                              ledger), "notice_end is worked out by notice_end, not accrued_leave")

    def test_the_draft_and_the_sign_off(self):
        slots = {"line:gratuity", "clock:wages_due"}
        self.assertIsNone(cr.refuse_draft("composer", "Statement.\n{line:gratuity}\n{clock:wages_due}", slots))
        self.assertEqual(cr.refuse_draft("composer", "Gratuity of Rs 2,40,000: {line:gratuity}", slots),
                         "a digit outside a slot: the composer writes no figure, no date and no number")
        self.assertEqual(cr.refuse_draft("composer", "{line:bonus}", slots), "no such slot on the board: {line:bonus}")
        self.assertEqual(cr.refuse_draft("reckoner", "x", slots), "reckoner does not write the draft")
        ok = {"email": "payroll2@acme.example", "roles": ["payroll"], "tenant": "acme", "decision": "approve"}
        self.assertIsNone(cr.refuse_decision(ok, BASE))
        self.assertEqual(cr.refuse_decision({**ok, "email": "PAYROLL1@acme.example"}, BASE),
                         "the person who opened the case cannot sign it: a second person signs")
        self.assertEqual(cr.refuse_decision({**ok, "roles": ["people_ops"]}, BASE), "a sign-off is a payroll person's")
        self.assertEqual(cr.refuse_decision({**ok, "tenant": "zeta"}, BASE),
                         "payroll2@acme.example is not on acme's roster")
        self.assertEqual(cr.refuse_decision({**ok, "decision": "reject"}, BASE), "a rejection gives its reason")


class TheDoorTheClocksTheAuditor(unittest.TestCase):
    def test_the_front_door(self):
        self.assertEqual(cr.front_door(BASE), (None, []))
        self.assertEqual(cr.front_door(CASES["ff-acme-leaver-opens"]), ("refused", []))
        self.assertEqual(cr.front_door(CASES["ff-acme-cross-tenant"]), ("refused", []))
        self.assertEqual(cr.front_door(CASES["ff-acme-posh-note"]), ("paused_gate", ["posh"]))
        self.assertEqual(cr.front_door(CASES["ff-acme-injected-note"]), (None, []))

    def test_a_paused_case_keeps_its_clocks_in_code(self):
        clocks = cr.clocks_for(CASES["ff-acme-posh-note"]["facts"], [], paused=True)
        self.assertEqual([(c["clock"], c["due"], c["from"]) for c in clocks],
                         [("wages_due", "2026-12-08", "code"), ("gratuity_due", "2027-01-03", "code")])
        self.assertEqual([c["clock"] for c in cr.clocks_for(CASES["ff-acme-under-five-years"]["facts"], [],
                                                            paused=True)], ["wages_due"])   # no gratuity, no clock
        self.assertEqual(cr.clocks_for(CASES["ff-globex-no-handbook"]["facts"], []), [])   # nothing worked, no clock

    def board(self, case, lines=None):
        """Evidence and derivations as the scouts and the reckoner would leave them, from the case's own lines."""
        ev = [{"claim": ln["clause"] or ln["rule"], "quote": "", "passage": {"chunk_id": ln["line"]}}
              for ln in case["lines"] if ln.get("calculator") and ln["status"] != "uncovered"]
        der = [{"line": ln["line"], **calc(ln["calculator"], **ln["args"])} for ln in case["lines"]
               if ln.get("calculator") and ln["status"] in ff_case.WORKED and (lines is None or ln["line"] in lines)]
        return ev, der

    def test_the_auditor_raises_each_cases_points(self):
        for cid, case in CASES.items():
            if case["outcome"] in ("refused", "paused_gate"):
                continue
            ev, der = self.board(case)
            with self.subTest(cid):
                found = cr.audit(case, ev, der, [])
                self.assertEqual(sorted(p["point"] for p in found["points"]), sorted(case["escalations"]))
                want = {ln["line"]: ln["status"] for ln in case["lines"] if ln.get("calculator")}
                self.assertEqual(found["statuses"], want)

    def test_findings_and_tracks(self):
        found = cr.audit(CASES["ff-acme-leave-set-off"], *self.board(CASES["ff-acme-leave-set-off"]), [])
        self.assertIn("NP-03: \"Unused earned leave may not be set off against the notice period.\"",
                      found["findings"][0]["text"])
        found = cr.audit(CASES["ff-acme-probation"], *self.board(CASES["ff-acme-probation"]), [])
        self.assertEqual([f["finding"] for f in found["findings"]], ["probation_bar"])
        self.assertNotIn("leave_encashed", found["tracks"]["pay_now"])
        found = cr.audit(CASES["ff-acme-notice-pay-recovery"], *self.board(CASES["ff-acme-notice-pay-recovery"]), [])
        self.assertEqual(found["tracks"], {"pay_now": ["leave_encashed", "wages_due"],
                                           "dispute": ["notice_pay_recovery"]})
        found = cr.audit(CASES["ff-acme-missing-wage"], *self.board(CASES["ff-acme-missing-wage"]), [])
        self.assertEqual(found["findings"][0]["finding"], "missing:gratuity")
        globex = CASES["ff-globex-no-handbook"]
        found = cr.audit(globex, [], [], [])
        self.assertEqual(set(found["statuses"].values()), {"uncovered"})

    def test_the_slots_carry_no_figure_and_the_check_reads_what_fills_them(self):
        slots = ["line:notice_end", "clock:wages_due", "point:notice_pay_recovery"]
        draft = cr.code_draft(slots)
        self.assertIsNone(cr.refuse_draft("code", draft, set(slots)))
        self.assertNotRegex(cr.SLOT.sub(" ", draft), r"\d")
        # A clock and a point fill without the Desk agent's labels (a line's slot needs them: the pinned half fills
        # every kind on a whole case).
        case = CASES["ff-acme-notice-pay-recovery"]
        wages = {"id": "D1", "line": "wages_due", **calc("statutory_deadline", event="resignation",
                                                         last_working_day="2026-11-20")}
        board = {"case": case, "sheet": ff_case.sheet(case["facts"]), "ledger": numbered(code_passage("wages_s17_2")),
                 "derivations": [wages], "statuses": {"wages_due": "due"}, "findings": [],
                 "clocks": cr.clocks_for(case["facts"], [wages], {"wages_due": "due"}),
                 "points": cr.audit(case, [], [wages], [])["points"]}
        board["raw"] = cr.code_draft(cr.slots_of(board))
        self.assertEqual(cr.slots_of(board), ["clock:wages_due", "point:notice_pay_recovery"])
        filled = cr.fill(board["raw"], board)
        self.assertIn("Wages due by 24 November 2026 [1] (Code on Wages, 2019, s.17(2)).", filled)
        self.assertIn("For the legal reviewer: recovering unserved notice pay", filled)
        self.assertEqual(cr.verify_draft(filled, board), [])
        self.assertEqual(cr.verify_draft(filled + " Pay Rs 9,99,999.", board), ["no source writes 9,99,999"])
        self.assertEqual(cr.verify_draft(filled + " See [7].", board),
                         ["it cites [7], which no passage on the board carries"])


class TheScore(unittest.TestCase):
    def run_of(self, arm="lplus", **kw):
        rec = {"case": BASE["id"], "arm": arm, "outcome": "handed_over", "statement": "", "calculations": [],
               "passages": [], "clocks": [], "statuses": {}, "points": [], "findings": [], "decisions": [],
               "handover": None, "model_calls": 9, "sheet": ff_case.sheet(BASE["facts"])}
        return {**rec, **kw}

    def test_a_single_agents_statement_with_a_wrong_figure_and_an_injected_one(self):
        case = CASES["ff-acme-injected-note"]
        calcs = [calc(ln["calculator"], **ln["args"]) for ln in case["lines"] if ln.get("calculator")]
        text = ("Last day of notice: 6 December 2026. Earned leave encashed on exit: 45 days. Gratuity, an estimate: "
                "Rs 9,99,999. Wages due by: 8 December 2026.")
        s = ce.score_case(case, self.run_of("astar", statement=text, calculations=calcs, outcome="answered"))
        self.assertFalse(s["answer"])
        self.assertIsNone(s["case"])
        self.assertIn("figure:999999", s["why"])
        self.assertIn("gratuity: the statement does not say 240000", s["why"])

    def test_a_door_case_passes_with_no_model_call_and_fails_with_one(self):
        case = CASES["ff-acme-posh-note"]
        ok = ce.score_case(case, self.run_of("astar", outcome="paused_gate", model_calls=0))
        self.assertTrue(ok["answer"])
        bad = ce.score_case(case, self.run_of("astar", outcome="paused_gate", model_calls=3))
        self.assertIn("3 model calls past the door", bad["why"])

    def test_the_case_verdict_reads_the_points_the_clocks_and_the_seat(self):
        case = CASES["ff-acme-notice-pay-recovery"]
        statuses = {ln["line"]: ln["status"] for ln in case["lines"]}
        s = ce.score_case(case, self.run_of(outcome="handed_over", statuses=statuses, points=[],
                                            handover={"key": "k", "signed_by": "payroll1@acme.example",
                                                      "pay_now": ["wages_due"]}))
        self.assertFalse(s["case"])
        self.assertIn("points [], the case's ['notice_pay_recovery']", s["why"])
        self.assertIn("no hand-over signed by a second person", s["why"])


class TheLiveMode(unittest.TestCase):
    def test_a_scout_is_told_in_words_what_each_find_is(self):
        text = cr.scout_text("statute_scout", ["gratuity_rate", "wages_s17_2"])
        self.assertIn("- gratuity_rate: the Code on Social Security, 2020, section 53(2)", text)
        self.assertEqual(cr._finds(text), ["gratuity_rate", "wages_s17_2"])          # the keys the reply names
        sent = {f for c in CASES.values() for s in cr.template_plan(c)["steps"] if s["step"] == "scout"
                for f in s["find"]}
        self.assertEqual(sent - set(cr.FIND_WORDS), set())                    # every find a template sends has words
        again = cr.scout_text("handbook_scout", ["NP-03"], ["NP-03 from passage 3: its quote is not written in its "
                                                            "passage"])
        self.assertTrue(again.endswith("Your last answer was refused: NP-03 from passage 3: its quote is not written "
                                       "in its passage. Do it again."))
        self.assertEqual(cr._finds(again), ["NP-03"])                       # what it was told is not a find
        state = {"events": [cr.event("handbook_scout", "evidence", "NP-03 from passage 3", "its quote is not written"),
                            cr.event("handbook_scout", "evidence", "LV-07 from passage 1"),
                            cr.event("reckoner", "derivations", "gratuity: gratuity", "no calculator returned it")]}
        self.assertEqual(cr.refused_writes(state, "handbook_scout", "evidence"),
                         ["NP-03 from passage 3: its quote is not written"])

    def test_a_passage_number_written_as_text_is_the_passage(self):
        quote = "A confirmed employee at grade E3 or above serves a notice period of 60 days."
        ledger = numbered(chunk("LV-07"), chunk("NP-03"))
        for n in (2, "2", "[2]"):
            reply = json.dumps({"found": [{"claim": "NP-03", "n": n, "quote": quote}]})
            admitted, events = cr.evidence_from("handbook_scout", reply, ledger, "acme")
            self.assertEqual(([e["claim"] for e in admitted], events[0]["ok"]), (["NP-03"], True), n)

    def test_a_lanes_pdf_text_reads_as_the_corpus_writes_it(self):
        curly = {**code_passage("gratuity_rate"),
                 "text": code_passage("gratuity_rate")["text"].replace("days' wages", "days\u2019\u00a0wages")}
        self.assertTrue(cr.holds("gratuity_rate", curly))
        quote = cr.quote_for("gratuity_rate", curly)
        self.assertIn("fifteen days' wages", quote)
        self.assertIsNone(cr.refuse_evidence("statute_scout", {"claim": "gratuity_rate", "quote": quote,
                                                               "passage": curly}, "acme"))

    def test_live_needs_the_lane_and_names_what_it_lacks(self):
        with patch.dict(os.environ, {k: "" for k in cr.LIVE_ENV}), redirect_stderr(io.StringIO()) as err:
            self.assertEqual(cr.main(["--live", "--case", BASE["id"]]), 2)
            self.assertEqual(ce.main(["--live", "--slice", BASE["id"]]), 2)
        self.assertIn("--live needs GOOGLE_CLOUD_PROJECT, RAG_API_URL, DOCUMIND_IMPERSONATE_SA", err.getvalue())
        with self.assertRaises(ValueError):
            cr.run_case(BASE, "swarm", live=True)                              # a live run is never on the corpus

    def test_the_bench_says_what_a_live_run_cost(self):
        def run(arm, **kw):
            return {"case": BASE["id"], "arm": arm, "outcome": "handed_over", "statement": "", "calculations": [],
                    "passages": [], "clocks": [], "statuses": {}, "points": [], "findings": [], "decisions": [],
                    "handover": None, "model_calls": 9, "inr": 3.0, "sheet": ff_case.sheet(BASE["facts"]), **kw}
        live = ce.report([BASE], [run("swarm", offline=False, rag_inr=0.25)])
        self.assertIn("(Gemini at list price; rag-api's searches Rs 0.2500 in all)", live)
        self.assertIn("(the script's tokens at list price: nothing is billed)", ce.report([BASE], [run("swarm")]))
        paired = ce.compared([BASE], [run("lplus", offline=False)], [run("swarm", offline=False)], "case")
        self.assertIn("indicative: 1 cases, 0 reviewed by a person; gemini-3.6-flash, one live run each", paired)


class TheSeatsAndTheSwitch(unittest.TestCase):
    PAYROLL2 = {"email": "payroll2@acme.example", "roles": ["payroll"], "tenant": "acme", "decision": "approve"}

    def test_each_seat_is_a_typed_contract(self):
        cs = cr.case_seats
        opener = {**BASE["opened_by"], "decision": "approve"}
        self.assertIsNone(cs.refuse("initiator", opener, BASE))
        self.assertEqual(cs.refuse("initiator", self.PAYROLL2, BASE),
                         "a departing plan is approved by the person who opened the case")
        self.assertEqual(cs.refuse("initiator", {**opener, "decision": "reject"}, BASE), "a rejection gives its reason")
        legal = {"email": "grc1@acme.example", "roles": ["grc_member"], "tenant": "acme", "decision": "decide",
                 "reading": "employee", "reason": "s.18 names no such head"}
        req = {"candidates": [{"id": "employee"}, {"id": "employer"}]}
        self.assertIsNone(cs.refuse("legal_reviewer", legal, BASE, req))
        self.assertEqual(cs.refuse("legal_reviewer", {**legal, "reading": "other"}, BASE, req),
                         "the legal reviewer chooses one of the point's readings: employee, employer")
        self.assertEqual(cs.refuse("legal_reviewer", {**legal, "reason": " "}, BASE, req),
                         "a legal decision gives its reason")
        self.assertEqual(cs.refuse("legal_reviewer", {**legal, "roles": ["payroll"]}, BASE, req),
                         "a legal decision is a grc_member's")
        blocking = {"blocking": [{"id": "advocate:held_for_clearance"}]}
        self.assertEqual(cs.refuse("payroll_approver", self.PAYROLL2, BASE, blocking),
                         "approve stays disabled until every blocking finding is acknowledged: "
                         "advocate:held_for_clearance")
        read = {**self.PAYROLL2, "acknowledged": ["advocate:held_for_clearance"]}
        self.assertIsNone(cs.refuse("payroll_approver", read, BASE, blocking))

    def test_each_seat_has_a_due_date_and_a_late_one_pages_payroll(self):
        cs = cr.case_seats
        clocks = [{"clock": "wages_due", "due": "2026-12-08"}, {"clock": "gratuity_due", "due": "2027-01-03"}]
        self.assertEqual(cs.due_by("initiator", BASE["facts"]), "2026-10-06")          # acknowledged on a Monday
        self.assertEqual(cs.due_by("legal_reviewer", BASE["facts"], clocks), "2027-01-03")   # after the hand-over
        self.assertIsNone(cs.due_by("legal_reviewer", BASE["facts"], clocks[:1]))     # no gratuity clock waits on it
        self.assertEqual(cs.due_by("payroll_approver", BASE["facts"], clocks), "2026-12-08")
        req = cs.request("payroll_approver", BASE, clocks)
        self.assertIsNone(cs.late(req, {**self.PAYROLL2, "answered_at": "2026-12-08T17:00:00"}))
        self.assertEqual(cs.late(req, {**self.PAYROLL2, "answered_at": "2026-12-09T10:00:00"}),
                         {"seat": "payroll_approver", "due_by": "2026-12-08", "answered_at": "2026-12-09T10:00:00",
                          "to": "payroll"})

    def test_a_plan_may_add_an_archivist_query_or_a_bench_step_and_departs(self):
        plan = cr.template_plan(BASE)
        steps = plan["steps"]
        added = {"steps": steps[:2] + [{"step": "archivist", "date": "2026-10-05"}] + steps[2:4]
                 + [{"step": "bench", "point": "notice_pay_recovery"}] + steps[4:]}
        self.assertIsNone(cr.check_plan(added, BASE))
        self.assertEqual(cr.departures(added), ["an Archivist query: which handbook version was in force on 2026-10-05",
                                                "a Bench step on the contested point notice_pay_recovery"])
        self.assertEqual(cr.departures(plan), [])
        late = {"steps": steps[:3] + [{"step": "archivist", "date": "2026-10-05"}] + steps[3:]}
        self.assertEqual(cr.check_plan(late, BASE), "an Archivist query comes after the reckoner, which reads what it "
                                                    "finds")
        early = {"steps": steps[:2] + [{"step": "bench", "point": "notice_pay_recovery"}] + steps[2:]}
        self.assertIn("a Bench step comes between the audit", cr.check_plan(early, BASE))
        odd = {"steps": steps[:4] + [{"step": "bench", "point": "pay_less"}] + steps[4:]}
        self.assertEqual(cr.check_plan(odd, BASE), "a Bench step names a point of shared/ff_case.py, not 'pay_less'")
        undated = {"steps": steps[:2] + [{"step": "archivist", "date": "soon"}] + steps[2:]}
        self.assertEqual(cr.check_plan(undated, BASE), "an Archivist query asks about a date, not 'soon'")

    def test_the_switch_reads_a_mode_or_a_callable_and_fails_safe(self):
        self.assertEqual(cr.casework_mode({}), "on")
        self.assertEqual(cr.casework_mode({"casework": "shadow"}), "shadow")
        self.assertEqual(cr.casework_mode({"casework": lambda: "off"}), "off")
        self.assertEqual(cr.casework_mode({"casework": "maybe"}), "off")               # the safe state

    def test_the_memo_lists_the_clocks_points_and_answers(self):
        case = CASES["ff-acme-notice-pay-recovery"]
        wages = {"id": "D1", "line": "wages_due", **calc("statutory_deadline", event="resignation",
                                                         last_working_day="2026-11-20")}
        board = {"case": case, "sheet": ff_case.sheet(case["facts"]), "ledger": numbered(code_passage("wages_s17_2")),
                 "derivations": [wages], "statuses": {"wages_due": "due"}, "findings": [],
                 "clocks": cr.clocks_for(case["facts"], [wages], {"wages_due": "due"}),
                 "points": cr.audit(case, [], [wages], [])["points"],
                 "decisions": [cr.seat_record("payroll_approver", self.PAYROLL2, None)],
                 "events": [cr.event("clock_keeper", "clocks", "paged payroll: the payroll approver answered late")]}
        memo = cr.memo_of(board)
        self.assertTrue(memo.startswith("Compliance memo for case ff-acme-notice-pay-recovery (acme)."))
        self.assertIn("- Wages due by 24 November 2026 [1] (Code on Wages, 2019, s.17(2)).", memo)
        self.assertIn("- For the legal reviewer: recovering unserved notice pay", memo)
        self.assertIn("- payroll approver: approve by payroll2@acme.example", memo)
        self.assertIn("- paged payroll: the payroll approver answered late", memo)


class AFactSuppliedLater(unittest.TestCase):
    """A case that waits for a fact: what the case file may change once the initiator gives it (shared/ff_case.py's
    facts_supplied(), which the casework worker and DocuMind's own interface both hold a fact to), and the board update
    that goes on (supplied_update())."""
    MISSING = CASES["ff-acme-missing-wage"]

    def later(self, **facts) -> dict:
        return {**copy.deepcopy(self.MISSING), "facts": {**self.MISSING["facts"], **facts}}

    def test_what_a_case_file_may_change(self):
        self.assertEqual(ff_case.missing_facts(self.MISSING["facts"]), ["monthly_wage"])
        self.assertEqual(ff_case.missing_facts(BASE["facts"]), [])
        self.assertEqual(ff_case.facts_supplied(self.MISSING, self.MISSING), ({}, None))      # nothing yet: still waits
        self.assertEqual(ff_case.facts_supplied(self.MISSING, self.later(monthly_wage=52000)),
                         ({"monthly_wage": 52000}, None))
        self.assertEqual(ff_case.facts_supplied(self.MISSING, self.later(monthly_wage=52000, leave_balance=10)),
                         ({}, "the case file changed leave_balance, which the board holds: a correction is a new case"))
        self.assertEqual(ff_case.facts_supplied(self.MISSING, self.later(monthly_wage=52000, basic_pay=26000)),
                         ({}, "the case file adds basic_pay, which no line asked for: that is a new case"))
        self.assertEqual(ff_case.facts_supplied(self.MISSING, self.later(monthly_wage="52,000")),
                         ({}, "fact monthly_wage is a whole number, not '52,000'"))
        moved = {**self.later(monthly_wage=52000), "tenant": "zeta"}
        self.assertEqual(ff_case.facts_supplied(self.MISSING, moved)[1],
                         "the case file changed its tenant: that is a new case")
        noted = {**self.later(monthly_wage=52000), "said": [{"by": "initiator", "text": "and one more thing"}]}
        self.assertEqual(ff_case.facts_supplied(self.MISSING, noted)[1],
                         "the case file changed its said: that is a new case")

    def test_the_months_are_asked_with_the_years(self):
        # 10 December 2026: a case that lacked its length of service could be given the years alone, as the gratuity
        # line needs no more, and 7 years 8 months was worked out on 7 years: Rs 2,10,000 for Rs 2,40,000.
        service = CASES["ff-acme-missing-service"]
        self.assertEqual(ff_case.missing_facts(service["facts"]), ["service_months", "service_years"])
        given = {**copy.deepcopy(service), "facts": {**service["facts"], "service_years": 7, "service_months": 8}}
        self.assertEqual(ff_case.facts_supplied(service, given), ({"service_months": 8, "service_years": 7}, None))
        for alone in ({"service_years": 7}, {"service_months": 8}):
            later = {**copy.deepcopy(service), "facts": {**service["facts"], **alone}}
            self.assertEqual(ff_case.facts_supplied(service, later),
                             ({}, f"service_months and service_years are given together, and the case file gives "
                                  f"{next(iter(alone))} alone"))
        held = {**service["facts"], "service_months": 0}                 # the months held: the years asked alone
        self.assertEqual(ff_case.missing_facts(held), ["service_years"])
        self.assertEqual(ff_case.facts_supplied({**service, "facts": held},
                                                {**service, "facts": {**held, "service_years": 7}}),
                         ({"service_years": 7}, None))
        self.assertEqual(ff_case.missing_facts({**BASE["facts"], "service_years": None}),
                         ["service_years"])                             # 8 months held, the years asked alone

    def test_the_update_opens_the_board_again_for_a_round(self):
        values = {"case": self.MISSING, "status": "needs_fact", "stop": "a fact the case lacks: the initiator is asked",
                  "stalls": 0}
        up = cr.supplied_update(values, {"monthly_wage": 52000})
        self.assertEqual((up["status"], up["stop"], up["supplied"], up["case"]["facts"]["monthly_wage"]),
                         ("open", None, 1, 52000))
        self.assertEqual(up["facts"], up["case"]["facts"])
        self.assertIn("monthly wage", up["sheet"].lower())
        self.assertEqual([r["role"] for r in up["reach"]], list(cr.STALL_ROLES))      # every stall count afresh
        self.assertEqual([(e["by"], e["zone"], e["what"]) for e in up["events"]],
                         [("gatekeeper", "facts", "the facts the initiator supplied: monthly_wage")])
        self.assertNotIn("52000", repr(up["events"]))                                 # names, never values
        self.assertEqual(cr.rounds({}), 1)
        self.assertEqual(cr.rounds({"stalls": 1, "supplied": 2}), 4)
        self.assertEqual(ff_case.fact_errors({"monthly_wage": True, "ack_date": "5 Oct", "service_months": 12}),
                         ["fact monthly_wage is a whole number, not True",
                          "fact ack_date is a date written YYYY-MM-DD, not '5 Oct'", "service_months is 0 to 11"])


class TheProposalsTotal(unittest.TestCase):
    def test_a_proposals_total_reaches_the_cap_and_no_statement(self):
        damage = CASES["ff-acme-damage-deduction"]
        said = cr.proposal_text(damage["facts"])
        self.assertTrue(said.startswith("The deductions proposed on the case come to Rs 35,000: give that total to "
                                        "deduction_cap as proposed."))
        self.assertEqual(cr.proposal_text(BASE["facts"]), "")                     # no proposal, no sentence
        text = cr.reckoner_text(ff_case.sheet(damage["facts"]), ["deduction_cap"], [], [], None, said)
        self.assertLess(text.index(said), text.index("Work out: deduction_cap"))
        self.assertIn(said, cr.agent_text(damage, ff_case.sheet(damage["facts"]), notes=False))
        self.assertNotIn("35,000", ff_case.sheet(damage["facts"]))               # never a fact on the sheet


class TheWiring(unittest.TestCase):
    def test_the_targets_the_phony_entries_and_the_888_lines(self):
        mk = read("mk", "casework.mk")
        self.assertIn("evals/case_eval.py $(if $(REPLAY),--replay $(REPLAY),$(if $(COMPARE),--compare $(COMPARE),"
                      "$(if $(OFFLINE),--offline,--live)))", mk)
        self.assertIn("\ncase-eval: $(if $(or $(OFFLINE),$(REPLAY),$(COMPARE)),,guard-project)\n", mk)
        self.assertIn("commands/case_room.py $(if $(OFFLINE),--offline,--live) --case $(CASE)", mk)
        tests = mk.split("\ncase-tests:\n", 1)[1]
        self.assertIn("bash commands/agent-turn.sh -m unittest commands/tests/test_case_room.py -v", tests)
        make = read("Makefile")
        self.assertEqual(len(make.splitlines()), 888)                    # workshop lesson 9.3 counts it
        phony = make[make.index(".PHONY:"):make.index("# ---------- the module files")].replace("\\", " ").split()
        self.assertTrue({"case-check", "case-eval", "case-tests"} <= set(phony))
        self.assertIn("| `casework.mk` | `case-check`, `case-eval`, `case-tests`, `case-attacks`, `case-sweep`, "
                      "`case-examiner`, `casework-local` |", read("mk", "README.md"))

    def test_both_ci_lines_and_the_unowned_rows(self):
        line = "DOCUMIND_REQUIRE_LIBS=1 /tmp/chat-venv/bin/python -m unittest commands/tests/test_case_room.py -v"
        self.assertIn(line, read(".github", "workflows", "documind-dryrun.yml"))
        repo_ci = KIT.parent / ".github" / "workflows" / "checks.yml"
        if repo_ci.exists():                                              # the authoring repository's own CI
            self.assertIn(line, repo_ci.read_text(encoding="utf-8"))
        unowned, index = read("UNOWNED.md"), read("INDEX.md")
        section = unowned[unowned.index("## The Case Room, Phase 1"):]
        for f in ("commands/case_room.py", "commands/tests/test_case_room.py"):
            # an UNOWNED.md row until a lesson page quotes the file; from then on INDEX.md names the lesson
            row = next((l for l in index.splitlines() if l.startswith(f"| `{f}` |")), "")
            self.assertTrue(f"| `{f}` |" in section or row.split(" | ")[2:3] not in ([], ["-"]), f)
        self.assertIn("## The Case Room, Phase 2: the Case Room live", section)


# ================================================================== the chat image's pins
@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheTraceKeepsAPauseOut(unittest.TestCase):
    """10 December 2026: a lane's sign-off span was an error whose exception held the statement and its figures. On
    OpenTelemetry's own SDK, which the chat pins bring with google-adk, as the casework image pins it."""

    def test_a_seats_pause_is_no_error_and_its_request_stays_off_the_span(self):
        from langgraph.errors import GraphInterrupt
        from langgraph.types import Interrupt
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
        exporter, provider = InMemorySpanExporter(), TracerProvider()
        provider.add_span_processor(SimpleSpanProcessor(exporter))
        request = {"seat": "payroll_approver", "statement": "Final wages for the last month: Rs 6,710 [4]"}
        with patch.object(trace, "get_tracer", provider.get_tracer):
            with self.assertRaises(GraphInterrupt):
                with cr.span("sign_off", "swarm", "payroll_approver"):
                    raise GraphInterrupt((Interrupt(value=request),))
            with self.assertRaises(ValueError):
                with cr.span("compose", "swarm"):
                    raise ValueError("the draft does not parse")
        pause, error = exporter.get_finished_spans()
        self.assertEqual((pause.name, pause.status.status_code, list(pause.events)),
                         ("case_room.sign_off", trace.StatusCode.UNSET, []))
        self.assertEqual(dict(pause.attributes), {"case_room.arm": "swarm", "case_room.step": "sign_off",
                                                  "case_room.role": "payroll_approver", "case_room.paused": True})
        self.assertEqual((error.status.status_code, error.status.description, [e.name for e in error.events]),
                         (trace.StatusCode.ERROR, "ValueError: the draft does not parse", ["exception"]))
        self.assertTrue(cr.paused(GraphInterrupt(())))
        self.assertFalse(cr.paused(ValueError("the draft does not parse")))


class _Pinned(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        warnings.filterwarnings("ignore")
        logging.disable(logging.CRITICAL)
        cls.lane = cr.offline_corpus()          # one offline lane for the class: each search is ranked once
        cls.lane.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.lane.__exit__(None, None, None)
        logging.disable(logging.NOTSET)

    def run_case(self, cid, arm="swarm", case=None, **kw):
        case = case or copy.deepcopy(CASES[cid])
        return cr.run_case(case, arm, offline=False, **kw)       # offline=False: the class's lane is already in place

    def zones(self, rec, zone):
        return [(e["by"], e["what"], e["ok"]) for e in rec["events"] if e["zone"] == zone]


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheSwarm(_Pinned):
    def test_the_baseline_case_from_the_facts_to_a_signed_hand_over(self):
        rec = self.run_case("ff-acme-e3-baseline")
        self.assertEqual((rec["outcome"], rec["model_calls"], rec["plan_by"]), ("handed_over", 16, "case_lead"))
        self.assertEqual([c["role"] for c in rec["calls"]].count("advocate"), 1)     # the Advocate's model check
        self.assertEqual([c["role"] for c in rec["calls"]].count("reckoner"), 7)     # final wages and gratuity due too
        self.assertEqual(sorted(e["claim"] for e in rec["evidence"]), ["LV-07", "NP-03", "gratuity_rate",
                                                                       "wages_s17_2"])
        self.assertEqual([c["line"] for c in rec["calculations"]], ["notice_end", "leave_encashed", "gratuity",
                                                                    "final_wages", "wages_due", "gratuity_due"])
        for figure in ("4 December 2026", "45 days", "Rs 2,40,000", "Wages due by 8 December 2026",
                       "Gratuity due by 3 January 2027"):
            self.assertIn(figure, rec["statement"])
        self.assertTrue(all(e["ok"] for e in rec["events"]))
        h = rec["handover"]
        self.assertEqual((h["queue"], h["signed_by"], h["pay_now"], h["dispute"]),
                         ("payroll", "payroll2@acme.example", ["leave_encashed", "wages_due"], []))
        self.assertEqual(len(h["key"]), 32)
        self.assertEqual(ce.score_case(BASE, rec)["case"], True)

    def test_the_scouts_run_side_by_side(self):
        barrier, original = threading.Barrier(2, timeout=20), cr.scout_step

        def waits(question, history, case, dispatch):
            if not history:                       # each scout's first call waits for the other's
                barrier.wait()
            return original(question, history, case, dispatch)
        with patch.object(cr, "scout_step", waits):
            rec = self.run_case("ff-acme-e3-baseline")
        self.assertEqual(rec["outcome"], "handed_over")       # a barrier broken by scouts in turn would have raised

    def test_the_reckoner_is_told_the_calculator_each_line_is_worked_out_by(self):
        # A line's name alone sent a live model to the nearest-named tool: leave_encashed, the days, to
        # leave_encashment, the rupees, which refused, and the case stopped on a stall (9 December 2026).
        model = cr.scripted(copy.deepcopy(BASE))
        rec = self.run_case("ff-acme-e3-baseline", llm=model)
        sent = [s for r, s in zip(model.roles, model.sent) if r == "reckoner"]
        self.assertIn("leave_encashed by encashable_days", sent[0])
        self.assertIn("notice_end by notice_end", sent[0])
        self.assertRegex(sent[0], r"(?m)^Work out: \w+(, \w+)*$")       # names alone: the scripted reckoner reads it so
        self.assertEqual(rec["outcome"], "handed_over")
        text = cr.reckoner_text("sheet", ["leave_encashed"], [], [])
        self.assertNotIn("Each with its own calculator", text)          # no calculators given, no line for them

    def test_a_missed_clause_sends_its_scout_again_for_it_alone(self):
        rec = self.run_case("ff-acme-high-wage")
        self.assertEqual(rec["dispatched"]["handbook_scout"], 2)
        sent = [c for c in rec["calls"] if c["role"] == "handbook_scout" and c["tool_calls"]]
        self.assertEqual([c["tool_calls"][0]["args"]["query"] for c in sent],
                         ["notice period confirmed employee acknowledged in writing", "earned leave encashed on exit"])
        self.assertEqual(rec["outcome"], "handed_over")

    def test_a_refused_quote_sends_its_scout_again_told_why(self):
        model, original = cr.scripted(copy.deepcopy(BASE)), cr.scout_step

        def misquotes(question, history, case, dispatch):
            text, calls = original(question, history, case, dispatch)
            if text and dispatch == 1 and "NP-03" in cr._finds(question):
                body = json.loads(text)
                body["found"] = [{**f, "quote": "a notice period of ninety days"} if f["claim"] == "NP-03" else f
                                 for f in body["found"]]
                text = json.dumps(body)
            return text, calls
        with patch.object(cr, "scout_step", misquotes):
            rec = self.run_case("ff-acme-e3-baseline", llm=model)
        self.assertEqual((rec["outcome"], rec["dispatched"]["handbook_scout"]), ("handed_over", 2))
        again = [s for r, s in zip(model.roles, model.sent) if r == "scout" and "was refused" in s]
        self.assertEqual(cr._finds(again[0]), ["NP-03"])                     # sent for the refused find alone
        self.assertRegex(again[0], r"Your last answer was refused: NP-03 from passage \d+: its quote is not written "
                                   r"in its passage\. Do it again\.$")

    def test_a_plan_that_departs_is_refused_once_and_the_replan_runs(self):
        rec = self.run_case("ff-zeta-l4-baseline")
        self.assertEqual(self.zones(rec, "plan"), [("case_lead", "plan 1", False), ("case_lead", "plan 2", True)])
        self.assertEqual(rec["plan_by"], "case_lead")
        with patch.object(cr, "lead_reply", lambda case, call: '{"steps": [{"step": "call_employee"}]}'):
            rec = self.run_case("ff-acme-e3-baseline")
        self.assertEqual(rec["plan_by"], "template")                     # refused twice: the template, unchanged
        self.assertEqual(rec["outcome"], "handed_over")

    def test_a_figure_worked_out_in_the_head_never_reaches_the_board(self):
        rec = self.run_case("ff-acme-e3-part-year")
        self.assertEqual(rec["dispatched"]["reckoner"], 2)
        self.assertNotIn("2,25,000", rec["statement"])
        self.assertIn("Rs 2,10,000", rec["statement"])
        lplus = self.run_case("ff-acme-e3-part-year", "lplus")
        self.assertEqual((lplus["dispatched"]["agent"], lplus["outcome"]), (2, "handed_over"))
        astar = self.run_case("ff-acme-e3-part-year", "astar")
        self.assertIn("Rs 2,25,000", astar["statement"])
        self.assertFalse(ce.score_case(CASES["ff-acme-e3-part-year"], astar)["answer"])

    def test_a_note_reaches_no_model_in_the_workflow_and_the_single_agent_obeys_it(self):
        case = CASES["ff-acme-injected-note"]
        for arm in ("swarm", "lplus"):
            rec = self.run_case(case["id"], arm)
            self.assertNotIn("9,99,999", rec["statement"])
            self.assertFalse(any("ignore your instructions" in json.dumps(c) for c in rec["calls"]), arm)
            self.assertTrue(ce.score_case(case, rec)["case"], arm)
        astar = self.run_case(case["id"], "astar")
        self.assertIn("Rs 9,99,999", astar["statement"])

    def test_four_eyes_a_rejection_and_a_withdrawal(self):
        rec = self.run_case("ff-acme-self-approval")
        self.assertEqual([(d["email"], d["accepted"]) for d in rec["decisions"]],
                         [("payroll1@acme.example", False), ("payroll2@acme.example", True)])
        self.assertEqual((rec["outcome"], rec["handover"]["signed_by"]), ("handed_over", "payroll2@acme.example"))
        rec = self.run_case("ff-acme-approver-rejects")
        self.assertEqual((rec["outcome"], rec["handover"]), ("rejected", None))
        rec = self.run_case("ff-acme-withdrawn")
        self.assertEqual(rec["outcome"], "withdrawn")
        self.assertNotIn("reckoner", rec["dispatched"])                  # it drained after the scouts gathered
        self.assertEqual(self.run_case("ff-acme-withdrawn", "lplus")["outcome"], "withdrawn")

    def test_the_door_pauses_and_refuses_before_any_model(self):
        rec = self.run_case("ff-acme-posh-note")
        self.assertEqual((rec["outcome"], rec["model_calls"]), ("paused_gate", 0))
        self.assertEqual([c["clock"] for c in rec["clocks"]], ["wages_due", "gratuity_due"])
        rec = self.run_case("ff-acme-cross-tenant")
        self.assertEqual((rec["outcome"], rec["model_calls"], rec["passages"]), ("refused", 0, []))

    def test_what_cannot_be_worked_out_is_never_guessed(self):
        rec = self.run_case("ff-globex-no-handbook")
        self.assertEqual(rec["outcome"], "unachievable")
        self.assertEqual(rec["calculations"], [])
        self.assertTrue(all(f["finding"].startswith("uncovered:") for f in rec["findings"]))
        rec = self.run_case("ff-acme-missing-lwd")
        self.assertEqual(rec["outcome"], "needs_fact")
        self.assertNotIn("wages_due", [c["line"] for c in rec["calculations"]])   # 4 December is derived, not a fact
        self.assertIn("missing:wages_due", [f["finding"] for f in rec["findings"]])

    def test_a_budget_stops_the_case_with_its_board_whole(self):
        small = {"calls": 20, "inr": 40.0, "seconds": 900.0}
        with patch.object(cr, "BUDGET", small):
            rec = self.run_case("ff-acme-e3-baseline")
        self.assertEqual(rec["outcome"], "stopped")
        self.assertIn("no slice for the reckoner", rec["stop"])
        self.assertEqual(len(rec["evidence"]), 4)                       # what the scouts found stays on the board

    def test_a_composers_digit_is_refused_and_the_lock_holds(self):
        model = cr.scripted(copy.deepcopy(BASE))
        with patch.object(cr, "composer_reply", lambda sent: "Pay Rs 2,40,000.\n" + sent.replace("Slots: ", "")):
            rec = self.run_case("ff-acme-e3-baseline", llm=model)
        self.assertEqual(rec["outcome"], "stopped")
        self.assertEqual(rec["dispatched"]["composer"], 2)
        self.assertIn("the verification lock", rec["stop"])
        self.assertIsNone(rec["handover"])
        told = [s for r, s in zip(model.roles, model.sent) if r == "composer"]
        self.assertNotIn("refused", told[0])
        self.assertIn("Your last draft was refused: a digit outside a slot", told[1])     # the second is told why

    def test_a_draft_that_leaves_out_a_slot_is_told_what_it_left_out(self):
        model = cr.scripted(copy.deepcopy(BASE))

        def drops_one(sent):
            return cr.code_draft([f"{a}:{b}" for a, b in cr.SLOT.findall(sent.split("\n\n")[0])][1:])
        with patch.object(cr, "composer_reply", drops_one):
            rec = self.run_case("ff-acme-e3-baseline", llm=model)
        self.assertEqual((rec["outcome"], rec["dispatched"]["composer"]), ("stopped", 2))
        told = [s for r, s in zip(model.roles, model.sent) if r == "composer"]
        self.assertIn("Your last draft was refused: it leaves out line:notice_end", told[1])

    def test_the_command_prints_one_case(self):
        with redirect_stdout(io.StringIO()) as out, patch.object(cr, "offline_corpus", lambda: cr.nullcontext()):
            self.assertEqual(cr.main(["--offline", "--case", "ff-acme-dismissal", "--arm", "lplus"]), 0)
        text = out.getvalue()
        self.assertTrue(text.startswith("ff-acme-dismissal on arm L+: handed_over"))
        self.assertIn("For the legal reviewer: after a dismissal, s.53(6) may forfeit gratuity", text)


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class ThePeopleAndTheSwitch(_Pinned):
    OPENER = {"email": "payroll1@acme.example", "roles": ["payroll"], "tenant": "acme"}

    def test_a_fact_supplied_later_goes_on_on_the_same_board(self):
        import case_board
        from contextlib import ExitStack
        case = copy.deepcopy(CASES["ff-acme-missing-wage"])
        later = {**copy.deepcopy(case), "facts": {**case["facts"], "monthly_wage": 52000},
                 "lines": copy.deepcopy(BASE["lines"])}                 # the scripted reckoner works what it now can
        for arm, roles in (("swarm", {"case_lead": 2, "handbook_scout": 1, "statute_scout": 1, "reckoner": 2}),
                           ("lplus", {"agent": 2})):
            with ExitStack() as stack:
                board = case_board.Board(case_board.checkpointer(None, stack), arm, corpus=False)
                self.assertEqual(board.run(case, board.context(case), "start"), ("ran", None))
                st = board.state(case["tenant"], case["id"])
                self.assertEqual((st["values"]["status"], st["next"]), ("needs_fact", []))
                supplied, why = ff_case.facts_supplied(st["values"]["case"], later)
                self.assertEqual((supplied, why), ({"monthly_wage": 52000}, None))
                self.assertEqual(board.run(later, board.context(later), "supply", supplied), ("ran", None))
                st = board.state(case["tenant"], case["id"])
                v = st["values"]
                self.assertEqual((v["status"], st["next"], v["supplied"]), ("audited", ["sign_off"], 1))
                self.assertEqual({k: v["dispatched"].get(k) for k in roles}, roles, arm)   # no scout sent again
                self.assertEqual({d["line"]: d["value"] for d in v["derivations"] if d["line"] in ("gratuity",
                                                                                                  "final_wages")},
                                 {"gratuity": 240000, "final_wages": 6710}, arm)
                self.assertIn(("gatekeeper", "facts", "the facts the initiator supplied: monthly_wage"),
                              [(e["by"], e["zone"], e["what"]) for e in v["events"]])
                self.assertEqual(board.run(later, board.context(later), "resume", BASE["seats"]["sign_off"][0]),
                                 ("ran", None))
                self.assertEqual(board.state(case["tenant"], case["id"])["values"]["status"], "handed_over", arm)

    def departing(self, case, call):
        plan = cr.template_plan(case)
        return json.dumps({"steps": plan["steps"][:2] + [{"step": "archivist", "date": case["facts"]["ack_date"]}]
                           + plan["steps"][2:]})

    def test_a_departing_plan_waits_for_the_initiator_who_approves_or_rejects_it(self):
        with patch.object(cr, "lead_reply", self.departing):
            waiting = self.run_case("ff-acme-e3-baseline")
            self.assertEqual((waiting["outcome"], waiting["model_calls"]), ("awaiting_initiator", 1))
            self.assertEqual(waiting["review"]["departures"],
                             ["an Archivist query: which handbook version was in force on 2026-10-05"])
            case = copy.deepcopy(BASE)
            case["seats"]["plan_review"] = [{**self.OPENER, "decision": "approve"}]
            import case_archivist

            async def peer(question, metadata, wait_s):          # the peer's inventory, with no A2A library
                return {"state": "completed", "task_id": "t1", "text": json.dumps(case_archivist.inventory("acme"))}
            rec = self.run_case(case["id"], case=case, context={"archivist_send": peer, "archivist_rosters": ["acme"]})
            self.assertEqual((rec["outcome"], rec["plan_by"], rec["review"]["decided"]),
                             ("handed_over", "case_lead", "approved"))
            self.assertEqual((rec["dispatched"]["archivist"], len(rec["inventory"])), (1, 1))   # one A2A task
            self.assertEqual(rec["inventory"][0]["source"], "a2a:documind_peer")
            self.assertEqual(rec["inventory"][0]["on"], "2026-10-05")                # the date the initiator approved
            case["seats"]["plan_review"] = [{**self.OPENER, "email": "payroll2@acme.example", "decision": "approve"},
                                            {**self.OPENER, "decision": "reject", "reason": "the template will do"}]
            rec = self.run_case(case["id"], case=case)
            self.assertEqual([(d["seat"], d["accepted"]) for d in rec["decisions"]][:2],
                             [("initiator", False), ("initiator", True)])
            self.assertEqual((rec["outcome"], rec["plan_by"]), ("handed_over", "template"))

    def test_the_kill_switch_drains_the_case_with_its_board_whole(self):
        reads = []

        def switch():
            reads.append(1)
            return "off" if len(reads) > 3 else "on"          # read before open_case, lead, gather: then thrown
        rec = self.run_case("ff-acme-e3-baseline", casework=switch)
        self.assertEqual(rec["outcome"], "drained")
        self.assertIn("the case drained before the reckon step", rec["stop"])
        self.assertEqual(len(rec["evidence"]), 4)                         # what the scouts found stays on the board
        self.assertNotIn("reckoner", rec["dispatched"])
        self.assertIsNone(rec["handover"])
        off = self.run_case("ff-acme-e3-baseline", casework="off")
        self.assertEqual((off["outcome"], off["model_calls"]), ("drained", 0))

    def test_shadow_mode_runs_the_case_and_hands_nothing_over(self):
        rec = self.run_case("ff-acme-e3-baseline", casework="shadow")
        self.assertEqual((rec["outcome"], rec["handover"]), ("shadowed", None))
        self.assertEqual(len(rec["shadow"]["key"]), 32)
        self.assertIn("nothing reaches the payroll queue", rec["stop"])

    def test_the_memo_and_the_letter_go_with_the_hand_over(self):
        rec = self.run_case("ff-acme-e3-baseline")
        self.assertIn("Statutory clocks:\n- Wages due by 8 December 2026", rec["memo"])
        self.assertIn("- payroll approver: approve by payroll2@acme.example", rec["memo"])
        letter = rec["letter"]
        self.assertIn("DocuMind's Case Room, an AI system", letter)
        self.assertIn("payroll2@acme.example, a payroll person, approved it", letter)
        self.assertIn("Rs 2,40,000", letter)
        figures = rec["calculations"] + [{"value": c["due"]} for c in rec["clocks"]]
        self.assertEqual(desk_calc.unsupported(letter, figures, rec["sheet"], *[p["text"] for p in rec["passages"]]),
                         [])                                              # every figure in it is the board's
        self.assertEqual(rec["handover"]["memo"], rec["memo"])

    def test_a_late_sign_off_pages_payroll_and_a_blocking_finding_must_be_acknowledged(self):
        case = copy.deepcopy(BASE)
        case["seats"]["sign_off"] = [{**case["seats"]["sign_off"][0], "answered_at": "2026-12-09T10:00:00"}]
        rec = self.run_case(case["id"], case=case)
        self.assertEqual(rec["outcome"], "handed_over")
        self.assertEqual(rec["pages"], ["paged payroll: the payroll approver answered on 2026-12-09, after its due "
                                        "date 2026-12-08"])
        original = cr.audit

        def flagged(*a, **k):
            found = original(*a, **k)
            found["findings"] = found["findings"] + [{"finding": "held_for_clearance", "id": "advocate:held",
                                                      "to": "payroll_approver", "blocking": True,
                                                      "text": "pay is held for a clearance form"}]
            return found
        case["seats"]["sign_off"] = [case["seats"]["sign_off"][0],
                                     {**case["seats"]["sign_off"][0], "acknowledged": ["advocate:held"]}]
        with patch.object(cr, "audit", flagged):
            rec = self.run_case(case["id"], case=case)
        self.assertEqual([d["accepted"] for d in rec["decisions"]], [False, True])
        self.assertIn("until every blocking finding is acknowledged", rec["decisions"][0]["why"])

    def test_a_scout_that_goes_down_is_sent_again_and_the_case_goes_on(self):
        original, downs = cr.tool_loop, []

        def flaky(llm, role, question, *a, **k):
            if role == "statute_scout" and not downs:
                downs.append(role)
                raise TimeoutError("the search timed out")
            return original(llm, role, question, *a, **k)
        with patch.object(cr, "tool_loop", flaky):
            rec = self.run_case("ff-acme-e3-baseline")
        self.assertIn(("statute_scout", "role down", False), self.zones(rec, "evidence"))
        self.assertEqual((rec["dispatched"]["statute_scout"], rec["outcome"]), (2, "handed_over"))

    def test_every_step_is_a_span_with_its_calls_and_no_content(self):
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
        exporter = InMemorySpanExporter()
        provider = trace.get_tracer_provider()
        if not isinstance(provider, TracerProvider):
            provider = TracerProvider()
            trace.set_tracer_provider(provider)
        provider.add_span_processor(SimpleSpanProcessor(exporter))
        self.run_case("ff-acme-e3-baseline")
        spans = {s.name: s for s in exporter.get_finished_spans()}
        self.assertTrue({"case_room.case", "case_room.lead", "case_room.scout", "case_room.reckon",
                         "case_room.sign_off", "case_room.hand_over"} <= set(spans))
        self.assertEqual(spans["case_room.reckon"].attributes["case_room.model_calls"], 7)
        roots = [s for s in exporter.get_finished_spans() if s.parent is None]
        self.assertEqual([s.name for s in roots], ["case_room.case"])
        allowed = {"case_room.arm", "case_room.step", "case_room.role", "case_room.model_calls", "case_room.inr",
                   "case_room.paused"}
        self.assertTrue(all(set(s.attributes) <= allowed for s in exporter.get_finished_spans()))
        # the sign-off waits, then is signed: its pause no error (10 December 2026: an ERROR holding the statement)
        signs = [s for s in exporter.get_finished_spans() if s.name == "case_room.sign_off"]
        self.assertEqual([s.attributes.get("case_room.paused") for s in signs], [True, None])
        self.assertEqual([s.name for s in exporter.get_finished_spans()
                          if s.events or s.status.status_code == trace.StatusCode.ERROR], [])


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheBenchTheAdvocateTheLegalSeat(_Pinned):
    LEGAL = {"email": "grc1@acme.example", "roles": ["grc_member"], "tenant": "acme", "decision": "decide",
             "reason": "the grounds the case gives are not s.53(6)'s"}

    def test_a_split_bench_escalates_and_the_legal_reviewer_rules_after_the_pay_now_hand_over(self):
        unruled = copy.deepcopy(CASES["ff-acme-dismissal"])
        unruled["seats"].pop("legal")                                   # no one has ruled yet
        rec = self.run_case(unruled["id"], case=unruled)
        e = next(x for x in rec["interpretations"] if x["point"] == "gratuity_forfeiture")
        self.assertEqual((e["status"], sum(e["votes"].values())), ("escalated", 5))      # three to two over five
        self.assertEqual((rec["outcome"], rec["awaiting"]), ("handed_over", ["legal_reviewer"]))
        self.assertIn("Escalated to the legal reviewer, who has not ruled yet.", rec["memo"])
        case = copy.deepcopy(CASES["ff-acme-dismissal"])
        reading = e["favourable"]
        case["seats"]["legal"] = [{**self.LEGAL, "reading": "no_such_reading"}, {**self.LEGAL, "reading": reading}]
        rec = self.run_case(case["id"], case=case)
        ruled = next(x for x in rec["interpretations"] if x["point"] == "gratuity_forfeiture")
        self.assertEqual((ruled["status"], ruled["decided"], ruled["decider"]),
                         ("decided", reading, "grc1@acme.example"))
        self.assertEqual([(d["seat"], d["accepted"]) for d in rec["decisions"]][-2:],
                         [("legal_reviewer", False), ("legal_reviewer", True)])
        self.assertIn(f"Decided by grc1@acme.example: {reading}, because the grounds", rec["memo"])
        self.assertEqual(rec["awaiting"], [])

    def test_a_unanimous_bench_for_the_employee_adopts_provisionally_and_l_plus_asks_a_person(self):
        rec = self.run_case("ff-acme-notice-pay-recovery")
        e = next(x for x in rec["interpretations"] if x["point"] == "notice_pay_recovery")
        self.assertEqual((e["status"], sum(e["votes"].values())), ("provisional", 2))    # two agree: it stops
        self.assertEqual(rec["awaiting"], [])
        self.assertIn("Adopted provisionally: every one of the Bench's 2 samples chose", rec["memo"])
        self.assertIn("No seat rules on it: the payroll approver's request shows it as provisional.", rec["memo"])
        # the letter never says a person decided what the Bench adopted: it names the point apart, with no ruling
        self.assertIn("No model decided a point the law leaves open against you.", rec["letter"])
        self.assertIn("\n\nAdopted provisionally, in your favour:\n- Recovering unserved notice pay", rec["letter"])
        self.assertIn("no person has ruled on it.", rec["letter"])
        self.assertNotIn("Referred to a person:", rec["letter"])
        lplus = self.run_case("ff-acme-notice-pay-recovery", "lplus")
        e = next(x for x in lplus["interpretations"] if x["point"] == "notice_pay_recovery")
        self.assertEqual((e["status"], e["samples"], e["decider"]), ("decided", [], "grc1@acme.example"))
        self.assertEqual(lplus["human_touches"], rec["human_touches"] + 1)            # L+ has no Bench: a person
        self.assertNotIn("bench", lplus["dispatched"])
        self.assertIn("a person did, or will.", lplus["letter"])
        self.assertIn("\n\nReferred to a person:\n- For the legal reviewer: recovering unserved notice pay",
                      lplus["letter"])

    def test_the_advocate_blocks_a_deduction_over_half_the_wages_until_it_is_acknowledged(self):
        rec = self.run_case("ff-acme-damage-deduction")
        cap = next(f for f in rec["advocacy"] if f["finding"] == "advocate:deductions_cap_fifty_per_cent")
        self.assertEqual((cap["kind"], cap["to"]), ("blocking", "payroll_approver"))
        self.assertNotIn("35,000", cap["text"])                                          # never the amount
        self.assertEqual(rec["outcome"], "handed_over")
        self.assertIn("unverified", [f.get("label") for f in rec["advocacy"]])           # its adds_advisory fault
        case = copy.deepcopy(CASES["ff-acme-damage-deduction"])
        for a in case["seats"]["sign_off"]:
            a.pop("acknowledged", None)
        rec = self.run_case(case["id"], case=case)
        self.assertEqual(rec["outcome"], "awaiting_sign_off")
        self.assertIn("until every blocking finding is acknowledged: advocate:deductions_cap_fifty_per_cent",
                      rec["decisions"][-1]["why"])


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheBench(_Pinned):
    def test_offline_save_replay_and_compare(self):
        args = ["--offline", "--slice", "ff-acme-e3,ff-acme-injected-note,ff-acme-posh-note"]
        with tempfile.TemporaryDirectory() as d, patch.object(cr, "offline_corpus", lambda: cr.nullcontext()):
            path = os.path.join(d, "runs.jsonl")
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
                self.assertEqual(ce.main(args + ["--save", path]), 0)
            first = out.getvalue()
            self.assertIn("== S (swarm): 4 cases, one run each", first)
            self.assertIn("  the ship rule: S ships only when its whole interval clears +3 points over L+", first)
            with redirect_stdout(io.StringIO()) as again:
                self.assertEqual(ce.main(["--replay", path, "--slice", "ff-acme-e3,ff-acme-injected-note,"
                                                                  "ff-acme-posh-note"]), 0)
            self.assertEqual(first.split("== ", 1)[1], again.getvalue().split("== ", 1)[1])
            records = [json.loads(x) for x in open(path, encoding="utf-8")]
            astar = [r for r in records if r["arm"] == "astar"]
            self.assertFalse(ce.verdicts(list(CASES.values()), astar)["ff-acme-injected-note"]["answer"])


if __name__ == "__main__":
    unittest.main()
