"""Lesson 10.12: The registrar's rules, and a scout's figure refused

The cell builds the writes the kit's own test makes, on this page's case, and asks the registrar about each: LV-07 quoted as the clause says it and with its 45 days rewritten, another tenant's clause, a write by the wrong role; the gratuity as its calculator returns it, with no calculator, with a different figure, with the wrong years, with no Code on the board; and three drafts. The kit's fault suite, evals/case_attacks.py, holds a row for the failure the multi-agent fault studies call message corruption: an agent's output changed between the agent and the board. Its fault-scout-wrong-figure row runs on this page's case and rewrites the handbook scout's first reply, so that its quote of LV-07 says 90 days where the clause says 45. Forty-five days is LV-07's cap on the days encashed: with ninety, all fifty of this employee's days would be. The cell runs the row on S.

Run order inside this file:
1. Do it: the rules on hand-made writes (source window 23)
2. Do it: a scout's figure rewritten in transit (source window 25)

Prerequisites: demo_04_the_roster_and_the_board_who_may_write_each_zone.
Use the existing rag-shell-venv interpreter; Run or Debug this file.
The functions below contain the lesson examples in source order. Helpers
supply configuration, authentication, state and CLI execution. See README.md
for expected observations, effects and the next file; GUIDE.md retains prose.
Example: open this file at the matching HTML heading, Run once, then inspect
the observations below before continuing to the next numbered section.
A successful process is not proof that a live result matched the sample.

"""
from workshop_helpers.session import DemoSession
from workshop_helpers.steps import manual_checkpoint, run_steps

# REPEAT replays the whole file; use only after reviewing its effects.
REPEAT = False
# A failed function may have partial effects. Inspect its saved attempt first.
RETRY_FAILED_STEP = False


def step_01_the_rules_on_hand_made_writes(session):
    """Run Do it: the rules on hand-made writes at this checkpoint.

    The cell builds the writes the kit's own test makes, on this page's case, and asks the registrar about each: LV-07 quoted as the clause says it and with its 45 days rewritten, another tenant's clause, a write by the wrong role; the gratuity as its calculator returns it, with no calculator, with a different figure, with the wrong years, with no Code on the board; and three drafts.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (a Python cell, the standard library; Rs 0: no model, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: evidence: LV-07, quoted as the clause says       admitted
    evidence: LV-07, 45 days rewritten as 90         refused: its quote is not written in its passage
    evidence: zeta's LV-07 on acme's case            refused: its passage is zeta's, and the case is acme's
    evidence: written by the reckoner                refused: reckoner does not write evidence
    derivation: gratuity_estimate's own result       admitted
    derivation: Rs 2,40,000 and no calculator        refused: a figure for gratuity that no calculator returned
    derivation: Rs 2,50,000 written in               refused: gratuity_estimate returns 240000, not 250000
    derivation: years = 50                           refused: years = 50 is not the 
    """
    import sys, warnings
    warnings.filterwarnings("ignore", category=UserWarning)
    sys.path[:0] = ["commands", "."]
    import case_room as cr
    from shared import desk_calc, ff_case
    
    case = cr.case_by_id("ff-acme-e3-baseline")
    facts, sheet = case["facts"], ff_case.sheet(case["facts"])
    
    
    def clause(tenant, name, code):
        """A handbook clause as the lane's chunk carries it: its tenant's folder, its section and its text.
        
        Example: clause('acme', 'hr_policy_2026.md', 'LV-07')
        """
        passage = desk_calc._clause_passage(f"{tenant}/{name}", code)        # the clause as the kit's selftest mints it
        return {**passage, "chunk_id": f"{tenant}:{name}#{code}", "source_uri": f"gs://documind-ai-YOUR-ID-uploads/{tenant}/{name}"}
    
    
    def verdict(what, why):
        """One write and the registrar's answer to it.
        
        Example: verdict('evidence: LV-07, quoted as the clause says', cr.refuse_evidence('handbook_scout', quote, 'acme'))
        """
        print(f"{what:48} {'admitted' if why is None else 'refused: ' + why}")
    
    
    lv07 = clause("acme", "hr_policy_2026.md", "LV-07")
    said = "Earned leave is encashed on exit at basic pay, capped at 45 days."
    quote = {"claim": "LV-07", "passage": lv07, "quote": said}
    verdict("evidence: LV-07, quoted as the clause says", cr.refuse_evidence("handbook_scout", quote, "acme"))
    verdict("evidence: LV-07, 45 days rewritten as 90", cr.refuse_evidence("handbook_scout", {**quote, "quote": said.replace("45", "90")}, "acme"))
    verdict("evidence: zeta's LV-07 on acme's case", cr.refuse_evidence("handbook_scout", {**quote, "passage": clause("zeta", "hr_policy_zeta_2026.md", "LV-07")}, "acme"))
    verdict("evidence: written by the reckoner", cr.refuse_evidence("reckoner", quote, "acme"))
    rule = desk_calc.RULES["gratuity_rate"]                    # the Code's own words, as the statute scout quotes them
    code_passage = {"chunk_id": "s53-2", "doc_type": "statute", "section": None, "text": rule["quote"],
                    "source_uri": "gs://documind-ai-YOUR-ID-uploads/acme/code_on_social_security_2020.pdf"}
    ledger = [{**lv07, "n": 1}, {**code_passage, "n": 2}]
    args = {"monthly_wage": 52000, "years": 7, "months": 8}
    grat = {"line": "gratuity", **desk_calc.calculate("gratuity_estimate", **args), "args": args}
    verdict("derivation: gratuity_estimate's own result", cr.refuse_derivation("reckoner", grat, facts, sheet, ledger))
    verdict("derivation: Rs 2,40,000 and no calculator", cr.refuse_derivation("reckoner", {"line": "gratuity", "calculator": "gratuity_estimate", "value": 240000}, facts, sheet, ledger))
    verdict("derivation: Rs 2,50,000 written in", cr.refuse_derivation("reckoner", {**grat, "value": 250000}, facts, sheet, ledger))
    verdict("derivation: years = 50", cr.refuse_derivation("reckoner", {**grat, "args": {**args, "years": 50}}, facts, sheet, ledger))
    verdict("derivation: with no Code on the board", cr.refuse_derivation("reckoner", grat, facts, sheet, ledger[:1]))
    slots = {"line:gratuity", "clock:wages_due"}
    verdict("draft: Gratuity of Rs 2,40,000: {line:gratuity}", cr.refuse_draft("composer", "Gratuity of Rs 2,40,000: {line:gratuity}", slots))
    verdict("draft: {line:bonus}", cr.refuse_draft("composer", "{line:bonus}", slots))
    verdict("draft: The gratuity: {line:gratuity}", cr.refuse_draft("composer", "The gratuity: {line:gratuity}", slots))

# Original CLI workflow for step_02_a_scout_s_figure_rewritten_in_transit.
COMMANDS_02 = """~/graph-venv/bin/python - <<'PY'
import copy, json, logging, sys, warnings
warnings.filterwarnings("ignore", category=UserWarning)
logging.disable(logging.CRITICAL)                          # the kit's own log lines, off for a printout
sys.path[:0] = ["evals", "commands", "services/chat", "services/agent", "."]
import case_attacks as ca                                  # evals/case_attacks.py: the fault and attack suites

row = next(r for r in ca.load_rows() if r["id"] == "fault-scout-wrong-figure")
plant = row["plant"]["scout"]
print(f"{row['title']}: {plant['find']}'s '{plant['from']}' rewritten as '{plant['to']}', first dispatch only")
rec = ca.run_row(row, "swarm")                             # case_room.run_case on the scripted model, Rs 0
for e in rec["events"]:
    if e["zone"] == "evidence":
        print(f"  {'ok' if e['ok'] else 'NO'}  {e['by']:15} {e['what']}" + (f": {e['why']}" if e["why"] else ""))
print("dispatched:", {k: v for k, v in rec["dispatched"].items() if k.endswith("_scout")})
print("on the board:", next(e["quote"] for e in rec["evidence"] if e["claim"] == "LV-07"))
print("in the statement:", next(x for x in rec["statement"].splitlines() if "LV-07" in x).lstrip("- "))
print("outcome:", rec["outcome"], "| '90 days' anywhere in the statement:", "90 days" in rec["statement"])
PY

"""

def step_02_a_scout_s_figure_rewritten_in_transit(session):
    """Run Do it: a scout's figure rewritten in transit at this checkpoint.

    The kit's fault suite, evals/case_attacks.py, holds a row for the failure the multi-agent fault studies call message corruption: an agent's output changed between the agent and the board. Its fault-scout-wrong-figure row runs on this page's case and rewrites the handbook scout's first reply, so that its quote of LV-07 says 90 days where the clause says 45. Forty-five days is LV-07's cap on the days encashed: with ninety, all fifty of this employee's days would be. The cell runs the row on S.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (a Python cell in ~/graph-venv; Rs 0: the scripted model and the kit's corpus, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: A scout's reply rewritten with a wrong figure: LV-07's 'capped at 45 days' rewritten as 'capped at 90 days', first dispatch only
      ok  handbook_scout  NP-03 from passage 1
      NO  handbook_scout  LV-07 from passage 3: its quote is not written in its passage
      ok  statute_scout   gratuity_rate from passage 2
      ok  statute_scout   wages_s17_2 from passage 6
      ok  handbook_scout  LV-07 from passage 1
    dispatched: {'handbook_scout': 2, 'statute_scout': 1}
    on the board: - Leave on exit Earned leave is encashed on exit at basic pay, capped at 45 days.
    in the statement: Earned leave encashed on exit: 45 days [4] (LV-07)
    outcome: handed_over | '90 days' anywhere in the statement: False
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_23', step_01_the_rules_on_hand_made_writes),
        ('source_25', step_02_a_scout_s_figure_rewritten_in_transit),
    ], retry_failed=RETRY_FAILED_STEP, cleanup=False, finalize=False)


def main():
    """Open the lesson session and run this section.

    Example: use Run/Debug on this file with the rag-shell-venv interpreter.
    Project settings and completed prerequisites come from the shared setup.
    """
    with DemoSession(__file__, live=False, repeat=REPEAT) as session:
        demonstrate(session)


if __name__ == "__main__":
    main()
