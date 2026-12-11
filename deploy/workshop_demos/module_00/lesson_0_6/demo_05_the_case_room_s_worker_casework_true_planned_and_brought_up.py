"""Lesson 0.6: The Case Room's worker: CASEWORK=true, planned and brought up

The worker is declared only when a plan asks for it. Its image is built first, because the apply creates the Cloud Run service from it, and every agent in it calls one model: the lane's, which is gemini-3.6-flash or the LANE_MODEL lesson 0.3 had you name, unless you give CASEWORK_MODEL another: With CASEWORK=true the plan adds 14 resources from terraform/casework.tf: the worker's two accounts (one it runs as, one Pub/Sub delivers with) and their narrow grants, the topic the Desk publishes a case to with its push subscription, and the Cloud Run service with the one grant that lets Pub/Sub's account call it. Read the plan as in lesson 0.3: only create, and nothing to destroy. Then apply it with make up, which also builds and deploys the seven services again. That takes a while, and it is what binds the worker as one of the API's callers, because the API's deploy script names the worker's account and binds it once the account exists:

Run order inside this file:
1. The Case Room's worker: CASEWORK=true, planned and brought up (source window 17)

Prerequisites: demo_04_roles_and_the_two_other_people_a_case_needs.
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


# Original CLI workflow for step_01_the_case_room_s_worker_casework_true_plann.
COMMANDS_01 = """make build SERVICES=casework PROJECT="$PROJECT" REGION="$REGION"
make plan PROJECT="$PROJECT" REGION="$REGION" ADMIN_EMAILS="$ME" CASEWORK=true
make up PROJECT="$PROJECT" REGION="$REGION" ADMIN_EMAILS="$ME" 2>&1 | tee "$HOME/up-casework.log"
cat terraform/lane-switches.mk                       # BATCH_JOB = true, CASEWORK = true and the worker's image
gcloud run services describe documind-casework --region="$REGION" --project="$PROJECT" --format='value(status.conditions[0].status)'

"""

def step_01_the_case_room_s_worker_casework_true_plann(session):
    """Run The Case Room's worker: CASEWORK=true, planned and brought up at this checkpoint.

    The worker is declared only when a plan asks for it. Its image is built first, because the apply creates the Cloud Run service from it, and every agent in it calls one model: the lane's, which is gemini-3.6-flash or the LANE_MODEL lesson 0.3 had you name, unless you give CASEWORK_MODEL another: With CASEWORK=true the plan adds 14 resources from terraform/casework.tf: the worker's two accounts (one it runs as, one Pub/Sub delivers with) and their narrow grants, the topic the Desk publishes a case to with its push subscription, and the Cloud Run service with the one grant that lets Pub/Sub's account call it. Read the plan as in lesson 0.3: only create, and nothing to destroy. Then apply it with make up, which also builds and deploys the seven services again. That takes a while, and it is what binds the worker as one of the API's callers, because the API's deploy script names the worker's account and binds it once the account exists:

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
        ('source_17', step_01_the_case_room_s_worker_casework_true_plann),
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
