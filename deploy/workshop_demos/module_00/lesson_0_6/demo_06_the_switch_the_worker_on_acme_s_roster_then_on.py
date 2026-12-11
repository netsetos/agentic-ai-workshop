"""Lesson 0.6: The switch: the worker on acme's roster, then on

One target, two writes: the roster first, so the switch never turns on for a worker the API would refuse. The worker searches the handbook and the law through the API, as its own account. The API admits a caller only if it may invoke the service, which step 5's deploy granted, and only if it is on the tenant's roster. make casework-switch puts the worker's account on acme's roster and then writes acme's casework switch, the way the Desk's own switches are written, with who set it and when:

Run order inside this file:
1. The switch: the worker on acme's roster, then on (source window 23)

Prerequisites: demo_05_the_case_room_s_worker_casework_true_planned_and_brought_up.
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


# Original CLI workflow for step_01_the_switch_the_worker_on_acme_s_roster_the.
COMMANDS_01 = """make casework-switch PROJECT="$PROJECT" TENANT=acme

"""

def step_01_the_switch_the_worker_on_acme_s_roster_the(session):
    """Run The switch: the worker on acme's roster, then on at this checkpoint.

    One target, two writes: the roster first, so the switch never turns on for a worker the API would refuse. The worker searches the handbook and the law through the API, as its own account. The API admits a caller only if it may invoke the service, which step 5's deploy granted, and only if it is on the tenant's roster. make casework-switch puts the worker's account on acme's roster and then writes acme's casework switch, the way the Desk's own switches are written, with who set it and when:

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash - run in the operator shell.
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
        ('source_23', step_01_the_switch_the_worker_on_acme_s_roster_the),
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
