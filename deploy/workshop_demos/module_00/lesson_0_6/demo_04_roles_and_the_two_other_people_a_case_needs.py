"""Lesson 0.6: Roles, and the two other people a case needs

These are the roles the kit knows, and the desks the two base roles open: make roles sets a person's roles exactly: the list you give replaces the list they had. So give yourself every role this course uses at once. payroll reads and moves payroll's cases and starts the Case Room; grc_member reads grievances and gives rulings; ic_member:hyderabad and ic_member:pune make you each office's Internal Committee member, so the POSH cases you raise while testing reach you. Lessons 5.6 and 5.8 set your roles again, with payroll still in the list. A case needs a leaver who raises it, a payroll person who starts the Case Room and is not the leaver, and a second payroll person who signs. You are the first payroll person. For the other two, use two more Google accounts you control. Which accounts can sign in depends on where your project lives (lesson 0.3, step 3). On a project inside an organization the UI's sign-in admits that organization's accounts only, so both must belong to it. On a project with no organization any Google account works once it is a test user on your consent screen, and free Gmail accounts are fine. Each needs three things: IAP's permission to open the UI, a place on acme's roster, and roles. Neither goes into ADMIN_EMAILS, which would also make them administrators and admit them to the admin dashboard.

Run order inside this file:
1. Roles, and the two other people a case needs (source window 11)
2. The second payroll person and the leaver (source window 13)

Prerequisites: demo_03_the_case_queues_who_receives_each_kind_of_case.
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


# Original CLI workflow for step_01_roles_and_the_two_other_people_a_case_need.
COMMANDS_01 = """make roles PROJECT="$PROJECT" TENANT=acme EMAIL="$ME" ROLES=employee,payroll,grc_member,ic_member:hyderabad,ic_member:pune
make roles PROJECT="$PROJECT" TENANT=acme EMAIL="$ME"            # read back

"""

def step_01_roles_and_the_two_other_people_a_case_need(session):
    """Run Roles, and the two other people a case needs at this checkpoint.

    These are the roles the kit knows, and the desks the two base roles open: make roles sets a person's roles exactly: the list you give replaces the list they had. So give yourself every role this course uses at once. payroll reads and moves payroll's cases and starts the Case Room; grc_member reads grievances and gives rulings; ic_member:hyderabad and ic_member:pune make you each office's Internal Committee member, so the POSH cases you raise while testing reach you. Lessons 5.6 and 5.8 set your roles again, with payroll still in the list.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash - run in the operator shell.
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe the printed/saved evidence for this heading; a zero exit alone is not proof.
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

# Original CLI workflow for step_02_the_second_payroll_person_and_the_leaver.
COMMANDS_02 = """SECOND="second.payroll@example.com"   # replace: a second Google account of yours, the payroll person who signs
LEAVER="the.leaver@example.com"       # replace: a third, the employee who leaves
for who in "$SECOND" "$LEAVER"; do
  gcloud iap web add-iam-policy-binding --project="$PROJECT" \\
    --resource-type=cloud-run --service=documind-ui --region="$REGION" \\
    --member="user:$who" --role=roles/iap.httpsResourceAccessor --format=none
done
make roster PROJECT="$PROJECT" TENANT=acme MEMBERS="$SECOND $LEAVER"
make roles PROJECT="$PROJECT" TENANT=acme EMAIL="$SECOND" ROLES=employee,payroll
make roles PROJECT="$PROJECT" TENANT=acme EMAIL="$LEAVER" ROLES=employee

"""

def step_02_the_second_payroll_person_and_the_leaver(session):
    """Run The second payroll person and the leaver at this checkpoint.

    A case needs a leaver who raises it, a payroll person who starts the Case Room and is not the leaver, and a second payroll person who signs. You are the first payroll person. For the other two, use two more Google accounts you control. Which accounts can sign in depends on where your project lives (lesson 0.3, step 3). On a project inside an organization the UI's sign-in admits that organization's accounts only, so both must belong to it. On a project with no organization any Google account works once it is a test user on your consent screen, and free Gmail accounts are fine. Each needs three things: IAP's permission to open the UI, a place on acme's roster, and roles. Neither goes into ADMIN_EMAILS, which would also make them administrators and admit them to the admin dashboard.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash - run in the operator shell, with your two other addresses.
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe the printed/saved evidence for this heading; a zero exit alone is not proof.
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_11', step_01_roles_and_the_two_other_people_a_case_need),
        ('source_13', step_02_the_second_payroll_person_and_the_leaver),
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
