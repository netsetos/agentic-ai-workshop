"""Lesson 0.3: A blank project, made ready for a plan

Every service on the lane that calls Gemini calls one model, gemini-3.6-flash unless the lane names another. Google does not open every model to every project. On 9 and 11 December 2026 the author's two new projects answered gemini-3.6-flash with a 404, while gemini-3.1-flash-lite answered on both. A lane built on a model its project cannot call deploys without an error and then fails every question, so preflight's last check asks the model before anything is built. On such a project it prints: Name the model that line gives, once, in this shell, and ask again. Every line should now read ok:

Run order inside this file:
1. If the last line is a MISS: the model your project can call (source window 17)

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


# Original CLI workflow for step_01_if_the_last_line_is_a_miss_the_model_your.
COMMANDS_01 = """export LANE_MODEL=gemini-3.1-flash-lite
make preflight PROJECT="$PROJECT" TFSTATE_BUCKET="$TFSTATE_BUCKET" REGION="$REGION"

"""

def step_01_if_the_last_line_is_a_miss_the_model_your(session):
    """Run If the last line is a MISS: the model your project can call at this checkpoint.

    Every service on the lane that calls Gemini calls one model, gemini-3.6-flash unless the lane names another. Google does not open every model to every project. On 9 and 11 December 2026 the author's two new projects answered gemini-3.6-flash with a 404, while gemini-3.1-flash-lite answered on both. A lane built on a model its project cannot call deploys without an error and then fails every question, so preflight's last check asks the model before anything is built. On such a project it prints: Name the model that line gives, once, in this shell, and ask again. Every line should now read ok:

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, only if preflight printed that MISS.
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
        ('source_17', step_01_if_the_last_line_is_a_miss_the_model_your),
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
