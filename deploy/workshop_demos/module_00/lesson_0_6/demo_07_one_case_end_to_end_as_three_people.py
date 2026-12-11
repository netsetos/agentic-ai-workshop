"""Lesson 0.6: One case end to end, as three people

The leaver raises it, you start it, the second payroll person signs it, and the leaver sees the hand-over. Keep three browser profiles open, one per account. Each step below says whose it is.

Run order inside this file:
1. One case end to end, as three people (source window 26)

Prerequisites: demo_06_the_switch_the_worker_on_acme_s_roster_then_on.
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


# Original CLI workflow for step_01_one_case_end_to_end_as_three_people.
COMMANDS_01 = """make cases PROJECT="$PROJECT" TENANT=acme

"""

def step_01_one_case_end_to_end_as_three_people(session):
    """Run One case end to end, as three people at this checkpoint.

    The leaver raises it, you start it, the second payroll person signs it, and the leaver sees the hand-over. Keep three browser profiles open, one per account. Each step below says whose it is.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash - run in the operator shell: the same cases, from the shell.
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe the printed/saved evidence for this heading; a zero exit alone is not proof.
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_26', step_01_one_case_end_to_end_as_three_people),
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
