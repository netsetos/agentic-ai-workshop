"""Lesson 10.12: On your lane: the case offline at Rs 0, then on Gemini

One make target prints one case's run: the registrar's events, the board's lines and clocks, the statement and the hand-over. make case-eval CASE=<id> runs one case of evals/ff_cases.jsonl through the Case Room and prints it as a person reads it. With OFFLINE=1, every role is the scripted model and every search is the kit's own corpus: no credential, no network, Rs 0. The make target runs commands/case_room.py in ~/graph-venv, lesson 5.4's venv with the chat image's pins; the first run builds it, which takes a few minutes.

Run order inside this file:
1. On your lane: the case offline at Rs 0, then on Gemini (source window 6)

Prerequisites: setup_prepare.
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


# Original CLI workflow for step_01_on_your_lane_the_case_offline_at_rs_0_then.
COMMANDS_01 = """make case-eval OFFLINE=1 CASE=ff-acme-e3-baseline

"""

def step_01_on_your_lane_the_case_offline_at_rs_0_then(session):
    """Run On your lane: the case offline at Rs 0, then on Gemini at this checkpoint.

    One make target prints one case's run: the registrar's events, the board's lines and clocks, the statement and the hand-over. make case-eval CASE=<id> runs one case of evals/ff_cases.jsonl through the Case Room and prints it as a person reads it. With OFFLINE=1, every role is the scripted model and every search is the kit's own corpus: no credential, no network, Rs 0. The make target runs commands/case_room.py in ~/graph-venv, lesson 5.4's venv with the chat image's pins; the first run builds it, which takes a few minutes.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (Rs 0: the scripted model and the kit's corpus, no network; the first run builds ~/graph-venv).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: ff-acme-e3-baseline on arm S: handed_over (achieved: signed by a second payroll person)
      16 model calls, Rs 3.3911 (the script's tokens at list price: nothing is billed); plan by case_lead; dispatched {"case_lead": 1, "handbook_scout": 1, "statute_scout": 1, "reckoner": 1, "composer": 1, "advocate": 1}
      ok              gatekeeper -> facts       the fact sheet
      ok               case_lead -> plan        plan 1
      ok          handbook_scout -> evidence    NP-03 from passage 1
      ok          handbook_scout -> evidence    LV-07 from passage 3
      ok           statute_scout -> evidence    gratuity_rate from passage 2
      ok           statute_scout -> evidence    wages_s17_2 from passage 6
      ok       
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_6', step_01_on_your_lane_the_case_offline_at_rs_0_then),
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
