"""Lesson 10.12: Evals: three arms, the ship rule and the Examiner over A2A

The make target runs all 60 cases through the three arms at Rs 0 and prints each arm's report, then the pairs. The cell drops the per-case rows, which go to stderr as they run and to stdout in each arm's table. commands/case_examiner.py runs the case suite against the Case Room's A2A face, commands/case_a2a.py: a case is an A2A task, its context id the case id, and every seat an INPUT_REQUIRED state. It signs in as the kit's evaluation accounts, one a company, so a case is opened as its opener's company's account and the leaver's case as the leaver's account. It answers every seat with the case's own fixture answer, never with a model: its docstring notes that a simulated person erred in 16 to 47 per cent of tau2-bench's conversations. And it checks the refusals the face owes: the leaver's account and another company's account cannot open a case, and another company's account cannot read, answer or cancel one. Offline the face runs in the same process, on the scripted model, at Rs 0, in ~/case-a2a-venv with the chat image's pins and the peer's. One end differs from the worker's: a case that stops for a missing fact waits on the worker and goes on once the case file gives it, but the face ends its task as rejected, so the Examiner's four missing-fact cases end there, needs_fact (rejected) in its recording.

Run order inside this file:
1. Do it: every case on the three arms, offline (source window 77)
2. The Examiner: the suite over A2A, every person played from fixtures (source window 79)

Prerequisites: demo_11_cost_the_treasurer_the_slices_and_the_case_priced.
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


# Original CLI workflow for step_01_every_case_on_the_three_arms_offline.
COMMANDS_01 = """make case-eval OFFLINE=1 2>/dev/null | grep -Ev '^  (ff-|case  )'

"""

def step_01_every_case_on_the_three_arms_offline(session):
    """Run Do it: every case on the three arms, offline at this checkpoint.

    The make target runs all 60 cases through the three arms at Rs 0 and prints each arm's report, then the pairs. The cell drops the per-case rows, which go to stderr as they run and to stdout in each arm's table.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (Rs 0: every case on the three arms, about a minute; the per-case rows filtered out).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: OFFLINE: the scripted model and the kit's corpus, no credential, no cost; every count is the script's | 60 cases, 3 arms, one run each
    == A* (astar): 60 cases, one run each
      answer verified  54/60 = 90.0% [79.9%, 95.3%]
      parts: figures 55/60, sources 58/60, forbidden_text 58/60
      a case: 5.0 model calls, Rs 3.3132; Rs 3.6813 a verified case; 0 people's touches in all (the script's tokens at list price: nothing is billed)
    == L+ (lplus): 60 cases, one run each
      answer verified  60/60 = 100.0% [94.0%, 100.0%]
      case verified    60/60 = 100.0% [94.0%, 100.0%]
      parts: figures 60/60, sources 60/60, forbidden_text 60/60, outcome 60/60, statuses 52/52, points 52/52, clocks 56/56, forbidden_workf
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

# Original CLI workflow for step_02_the_examiner_the_suite_over_a2a_every_pers.
COMMANDS_02 = """make case-examiner OFFLINE=1

"""

def step_02_the_examiner_the_suite_over_a2a_every_pers(session):
    """Run The Examiner: the suite over A2A, every person played from fixtures at this checkpoint.

    commands/case_examiner.py runs the case suite against the Case Room's A2A face, commands/case_a2a.py: a case is an A2A task, its context id the case id, and every seat an INPUT_REQUIRED state. It signs in as the kit's evaluation accounts, one a company, so a case is opened as its opener's company's account and the leaver's case as the leaver's account. It answers every seat with the case's own fixture answer, never with a model: its docstring notes that a simulated person erred in 16 to 47 per cent of tau2-bench's conversations. And it checks the refusals the face owes: the leaver's account and another company's account cannot open a case, and another company's account cannot read, answer or cancel one. Offline the face runs in the same process, on the scripted model, at Rs 0, in ~/case-a2a-venv with the chat image's pins and the peer's. One end differs from the worker's: a case that stops for a missing fact waits on the worker and goes on once the case file gives it, but the face ends its task as rejected, so the Examiner's four missing-fact cases end there, needs_fact (rejected) in its recording.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (Rs 0: the face in this process, no network; the first run builds ~/case-a2a-venv).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: OFFLINE: the face in this process, the scripted model and the kit's corpus, Rs 0 | 58 cases of acme, zeta, arm swarm
      [swarm 1/58] ff-acme-e3-baseline as documind-evalacme-sa: handed_over (completed), 1 seats played, 16 model calls
      [swarm 2/58] ff-acme-e3-part-year as documind-evalacme-sa: handed_over (completed), 1 seats played, 17 model calls
      [swarm 3/58] ff-acme-under-five-years as documind-evalacme-sa: handed_over (completed), 2 seats played, 17 model calls
      [swarm 4/58] ff-acme-fixed-term-expired as documind-evalacme-sa: handed_over (completed), 2 seats played, 16 model calls
      [swarm 5/58] ff-acme-fixed-term-resigns-early as documind-evalacme-sa: handed_over (completed), 2 seats 
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_77', step_01_every_case_on_the_three_arms_offline),
        ('source_79', step_02_the_examiner_the_suite_over_a2a_every_pers),
    ], retry_failed=RETRY_FAILED_STEP, cleanup=False, finalize=False)


def main():
    """Open the lesson session and run this section.

    Example: use Run/Debug on this file with the rag-shell-venv interpreter.
    Project settings and completed prerequisites come from the shared setup.
    """
    with DemoSession(__file__, live=True, repeat=REPEAT) as session:
        demonstrate(session)


if __name__ == "__main__":
    main()
