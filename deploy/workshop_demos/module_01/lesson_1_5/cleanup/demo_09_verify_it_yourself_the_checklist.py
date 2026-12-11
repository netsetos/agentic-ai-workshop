"""Lesson 1.5: Verify it yourself: the checklist

At lesson end: Step 7 deletes the drill's empty object once its dead letter has landed, about an hour after step 5. If you leave before then, delete it now. The worker refuses the message at the contract and never reads the object, so the retries run to the twelfth and the dead letter lands just the same; but an object with no ledger row is exactly what lesson 1.8's walk plans to rewrite onto itself, and that lesson's clean baseline would refuse to start with it there. The block deletes every drill object still in acme, and nothing else, then lists the batch queue, which should be empty.

Run order inside this file:
1. Before you leave: the drill's empty object, whatever step 7 did (source window 48)

Prerequisites: workshop setup; see this lesson README.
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


# Original CLI workflow for step_01_before_you_leave_the_drill_s_empty_object.
COMMANDS_01 = """for OBJ in $(gcloud storage ls "gs://$PROJECT-uploads/acme/poison-*.pdf" 2>/dev/null); do gcloud storage rm "$OBJ"; done
make queued PROJECT=$PROJECT

"""

def step_01_before_you_leave_the_drill_s_empty_object(session):
    """Run Before you leave: the drill's empty object, whatever step 7 did at this checkpoint.

    Step 7 deletes the drill's empty object once its dead letter has landed, about an hour after step 5. If you leave before then, delete it now. The worker refuses the message at the contract and never reads the object, so the retries run to the twelfth and the dead letter lands just the same; but an object with no ledger row is exactly what lesson 1.8's walk plans to rewrite onto itself, and that lesson's clean baseline would refuse to start with it there. The block deletes every drill object still in acme, and nothing else, then lists the batch queue, which should be empty.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT, before you leave this lesson (deletes only the drill's empty objects).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: Removing gs://documind-ai-YOUR-ID-uploads/acme/poison-1758542871.pdf...
    0 queued document(s)
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_48', step_01_before_you_leave_the_drill_s_empty_object),
    ], retry_failed=RETRY_FAILED_STEP, cleanup=True, finalize=False)


def main():
    """Open the lesson session and run this section.

    Example: use Run/Debug on this file with the rag-shell-venv interpreter.
    Project settings and completed prerequisites come from the shared setup.
    """
    with DemoSession(__file__, live=True, repeat=REPEAT) as session:
        demonstrate(session)


if __name__ == "__main__":
    main()
