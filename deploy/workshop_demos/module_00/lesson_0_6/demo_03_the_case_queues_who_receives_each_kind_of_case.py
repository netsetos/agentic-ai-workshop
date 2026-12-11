"""Lesson 0.6: The case queues: who receives each kind of case

acme's queues from the kit's file, with your address where the file says you@example.com. The kit ships acme's queues as a file, evals/desk/queues.acme.json, with 6 kinds in it: posh, grc, privacy, payroll, people, clause_prefixes. The POSH section names each office, hyderabad and pune, with its Internal Committee and the district's Local Committee, because the POSH Act gives every office its own committee. The file names you as you@example.com in 6 places, so copy it into your home folder with your own address instead. The target checks the whole file and refuses it whole when anything is wrong, and DRY_RUN=1 checks it without writing:

Run order inside this file:
1. The case queues: who receives each kind of case (source window 7)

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


# Original CLI workflow for step_01_the_case_queues_who_receives_each_kind_of.
COMMANDS_01 = """cd "$DEMO_ROOT"
sed "s/you@example.com/$ME/g" evals/desk/queues.acme.json > "$HOME/queues.acme.json"
make desk-queues PROJECT="$PROJECT" TENANT=acme FILE="$HOME/queues.acme.json" DRY_RUN=1   # checked, nothing written
make desk-queues PROJECT="$PROJECT" TENANT=acme FILE="$HOME/queues.acme.json"             # written
make desk-queues PROJECT="$PROJECT" TENANT=acme                                           # read back, and who reads nothing yet

"""

def step_01_the_case_queues_who_receives_each_kind_of(session):
    """Run The case queues: who receives each kind of case at this checkpoint.

    acme's queues from the kit's file, with your address where the file says you@example.com. The kit ships acme's queues as a file, evals/desk/queues.acme.json, with 6 kinds in it: posh, grc, privacy, payroll, people, clause_prefixes. The POSH section names each office, hyderabad and pune, with its Internal Committee and the district's Local Committee, because the POSH Act gives every office its own committee. The file names you as you@example.com in 6 places, so copy it into your home folder with your own address instead. The target checks the whole file and refuses it whole when anything is wrong, and DRY_RUN=1 checks it without writing:

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash - run in the operator shell, from the kit root.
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
        ('source_7', step_01_the_case_queues_who_receives_each_kind_of),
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
