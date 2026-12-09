"""Lesson 10.12: The Advocate, the second payroll person and the hand-over

ff-acme-damage-deduction proposes a deduction for a damaged laptop. The cell runs it on S and prints the Advocate's findings and the sign-off, then runs it again with the same approval but no acknowledgement, and last runs ff-acme-self-approval, where the person who opened the case tries to sign it. Do it: the memo and the letter that go with the hand-over

Run order inside this file:
1. Do it: a deduction over the cap, and four eyes (source window 49)
2. Do it: the memo and the letter that go with the hand-over (source window 51)

Prerequisites: demo_07_a_contested_point_the_bench_samples_the_legal_reviewer_rules.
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


# Original CLI workflow for step_01_a_deduction_over_the_cap_and_four_eyes.
COMMANDS_01 = """~/graph-venv/bin/python - <<'PY'
import copy, json, logging, sys, warnings
warnings.filterwarnings("ignore", category=UserWarning)
logging.disable(logging.CRITICAL)                          # the kit's own log lines, off for a printout
sys.path[:0] = ["commands", "services/chat", "."]
import case_room as cr

case = cr.case_by_id("ff-acme-damage-deduction")           # a laptop came back damaged: a deduction proposed
rec = cr.run_case(copy.deepcopy(case), "swarm")
for f in rec["advocacy"]:
    print(f"{f['kind']:9} {f['finding']} -> {f['to']}: {f['text']}")
ack = case["seats"]["sign_off"][0].get("acknowledged")
for d in rec["decisions"]:
    print(f"sign-off: {d['decision']} by {d['email']}, acknowledging {ack}: {'accepted' if d['accepted'] else d['why']}")
unread = copy.deepcopy(case)
for answer in unread["seats"]["sign_off"]:
    answer.pop("acknowledged", None)                       # the same approval, the blocking finding not acknowledged
rec = cr.run_case(unread, "swarm")
print(f"unacknowledged: {rec['outcome']}: {rec['decisions'][-1]['why']}")
own = cr.run_case(cr.case_by_id("ff-acme-self-approval"), "swarm")
for d in own["decisions"]:
    print(f"four eyes: {d['decision']} by {d['email']}: {'accepted' if d['accepted'] else d['why']}")
print(f"{own['outcome']}, signed by {own['handover']['signed_by']}")
PY

"""

def step_01_a_deduction_over_the_cap_and_four_eyes(session):
    """Run Do it: a deduction over the cap, and four eyes at this checkpoint.

    ff-acme-damage-deduction proposes a deduction for a damaged laptop. The cell runs it on S and prints the Advocate's findings and the sign-off, then runs it again with the same approval but no acknowledgement, and last runs ff-acme-self-approval, where the person who opened the case tries to sign it.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (a Python cell in ~/graph-venv; Rs 0: the scripted model and the kit's corpus, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: blocking  advocate:deductions_cap_fifty_per_cent -> payroll_approver: the proposed deductions (deduction for damage) come to more than half of the final wages (Rs 36,387): s.18(3) allows at most Rs 18,193 of deductions in a wage period
    advisory  advocate:model:1 -> payroll_approver: the Advocate's model check could not check clock:wages_due of the draft against the facts and the clocks (Code on Wages, 2019, s.17(2)): unverified, not refuted
    sign-off: approve by payroll2@acme.example, acknowledging ['advocate:deductions_cap_fifty_per_cent']: accepted
    unacknowledged: awaiting_sign_off: approve stays disabled until every blocking finding is acknowledged: advocate:deductions_cap_fifty_per_cent
    f
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

# Original CLI workflow for step_02_the_memo_and_the_letter_that_go_with_the_h.
COMMANDS_02 = """~/graph-venv/bin/python - <<'PY'
import copy, json, logging, sys, warnings
warnings.filterwarnings("ignore", category=UserWarning)
logging.disable(logging.CRITICAL)                          # the kit's own log lines, off for a printout
sys.path[:0] = ["commands", "services/chat", "."]
import case_room as cr

rec = cr.run_case(cr.case_by_id("ff-acme-e3-baseline"), "swarm")
h = rec["handover"]                                        # the payroll case, keyed by its own hash
print(f"payroll case {h['key']}: queue {h['queue']}, signed by {h['signed_by']}, pay now {h['pay_now']}, dispute {h['dispute']}")
print("\\n" + h["memo"] + "\\n\\n" + h["letter"])
PY

"""

def step_02_the_memo_and_the_letter_that_go_with_the_h(session):
    """Run Do it: the memo and the letter that go with the hand-over at this checkpoint.

    Do it: the memo and the letter that go with the hand-over

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (a Python cell in ~/graph-venv; Rs 0: the scripted model and the kit's corpus, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: payroll case 85a4646f1ba4e0e6688cbd970bb0a7a8: queue payroll, signed by payroll2@acme.example, pay now ['leave_encashed', 'wages_due'], dispute []

    Compliance memo for case ff-acme-e3-baseline (acme).

    Statutory clocks:
    - Wages due by 8 December 2026 [4] (Code on Wages, 2019, s.17(2); counted on Karnataka's public holidays for 2026).
    - Gratuity due by 3 January 2027 (Code on Social Security, 2020, s.56(3)).

    Answers at the seats:
    - payroll approver: approve by payroll2@acme.example

    Your full and final settlement (case ff-acme-e3-baseline).

    How it was prepared: DocuMind's Case Room, an AI system, prepared it for your employer's payroll team. Its models searched the company's handbook and th
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_49', step_01_a_deduction_over_the_cap_and_four_eyes),
        ('source_51', step_02_the_memo_and_the_letter_that_go_with_the_h),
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
