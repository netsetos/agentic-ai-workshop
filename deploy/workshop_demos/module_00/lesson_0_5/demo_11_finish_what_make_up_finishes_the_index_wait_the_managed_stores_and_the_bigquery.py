"""Lesson 0.5: Finish what make up finishes: the index wait, the managed stores and the BigQuery views

The kit's own make up does not stop at the deploy. Its recipe names what follows, and this runbook has done most of it by hand: the drift check in T7, the cookie secret in F2, the builds in F3, the deploys in F4 to F8 and the roster in the step before this one: Four remain, and they are the kit's targets, run as they are. wait-index blocks until Firestore's composite indexes leave CREATING. managed-stores switches RAG Engine on once for the project, makes a corpus for each tenant whose text may travel (acme and zeta) and pins acme to rag_engine and zeta to vertex_search, so one deployment answers from all three stores; the data stores themselves were declared by Terraform (managed_search=true). bq-views-when-ready creates the usage views the admin console reads, once the table they read exists: the log sink's table appears only after the API has answered a first request, so on a new lane it prints that the views are deferred and you create them after the first answer (step 13). vector-status prints the index's own vector count, 0 until the first document is ingested. These targets read the state Phase 2 wrote, because the bucket and prefix are the kit's. >> indexes READY, then >> managed stores ready: corpora for acme zeta; acme reads rag_engine, zeta vertex_search, globex the kit's rows, then >> bq-views deferred: the log sink's table appears after the API's first answer on a new lane (or the view statements' results, once it has answered), and the index's vector count, 0. Then the documents. Nothing above uploads any, so every store is still empty. First switch on the batch lane: the corpus's 86-, 116- and 236-page Acts would otherwise time out inside the worker's 600-second push window and be parsed again on every redelivery. make batch-job plans and applies the job and records the switch in terraform/lane-switches.mk, so every later plan keeps it. Deploying the services again through the kit gives the worker the job's name and a 60-page inline ceiling; make deploy-services deploys every service, not one, so allow about ten minutes. Then upload the corpus: Then the documents. Nothing above uploads any, so every store is still empty. First switch on the batch lane: the corpus's 86-, 116- and 236-page Acts would otherwise time out inside the worker's 600-second push window and be parsed again on every redelivery. make batch-job plans and applies the job and records the switch in terraform/lane-switches.mk, so every later plan keeps it. Deploying the services again through the kit gives the worker the job's name and a 60-page inline ceiling; make deploy-services deploys every service, not one, so allow about ten minutes. Then upload the corpus: The upload returns in seconds and the work happens behind it. A short document is parsed, embedded and written inside its own request, within about ten minutes of the upload. A PDF over the ceiling is not parsed there: the worker queues it and starts the batch job itself, one execution for each document it queues, so there is nothing for you to start. On the author's lane on 11 December 2026 the 86- and 116-page Acts took 12 to 19 minutes each, and the 236-page Act about half an hour. When no execution is still running, read the ledger:

Run order inside this file:
1. Finish what make up finishes: the index wait, the managed stores and the BigQuery views (source window 59)
2. Finish what make up finishes: the index wait, the managed stores and the BigQuery views (source window 60)
3. Finish what make up finishes: the index wait, the managed stores and the BigQuery views (source window 61)

Prerequisites: demo_10_tenants_put_people_and_services_on_the_rosters.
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


# Original CLI workflow for step_01_finish_what_make_up_finishes_the_index_wai.
COMMANDS_01 = """cd "${DEMO_ROOT:?Restore ~/rag-env.sh}" &&
make wait-index managed-stores bq-views-when-ready vector-status \\
  PROJECT="${PROJECT:?Restore ~/rag-env.sh}" REGION="${REGION:?Restore ~/rag-env.sh}"

"""

def step_01_finish_what_make_up_finishes_the_index_wai(session):
    """Run Finish what make up finishes: the index wait, the managed stores and the BigQuery views at this checkpoint.

    The kit's own make up does not stop at the deploy. Its recipe names what follows, and this runbook has done most of it by hand: the drift check in T7, the cookie secret in F2, the builds in F3, the deploys in F4 to F8 and the roster in the step before this one: Four remain, and they are the kit's targets, run as they are. wait-index blocks until Firestore's composite indexes leave CREATING. managed-stores switches RAG Engine on once for the project, makes a corpus for each tenant whose text may travel (acme and zeta) and pins acme to rag_engine and zeta to vertex_search, so one deployment answers from all three stores; the data stores themselves were declared by Terraform (managed_search=true). bq-views-when-ready creates the usage views the admin console reads, once the table they read exists: the log sink's table appears only after the API has answered a first request, so on a new lane it prints that the views are deferred and you create them after the first answer (step 13). vector-status prints the index's own vector count, 0 until the first document is ingested. These targets read the state Phase 2 wrote, because the bucket and prefix are the kit's.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash - the four closing targets, from the kit root.
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe the printed/saved evidence for this heading; a zero exit alone is not proof.
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

# Original CLI workflow for step_02_finish_what_make_up_finishes_the_index_wai.
COMMANDS_02 = """cd "${DEMO_ROOT:?Restore ~/rag-env.sh}" &&
make batch-job PROJECT="${PROJECT:?Restore ~/rag-env.sh}" REGION="${REGION:?Restore ~/rag-env.sh}" ADMIN_EMAILS="${ADMIN_EMAILS:?Restore ~/rag-env.sh}" &&
make deploy-services PROJECT="$PROJECT" REGION="$REGION" ADMIN_EMAILS="$ADMIN_EMAILS" &&
make ingest-corpus PROJECT="$PROJECT"

"""

def step_02_finish_what_make_up_finishes_the_index_wai(session):
    """Run Finish what make up finishes: the index wait, the managed stores and the BigQuery views at this checkpoint.

    >> indexes READY, then >> managed stores ready: corpora for acme zeta; acme reads rag_engine, zeta vertex_search, globex the kit's rows, then >> bq-views deferred: the log sink's table appears after the API's first answer on a new lane (or the view statements' results, once it has answered), and the index's vector count, 0. Then the documents. Nothing above uploads any, so every store is still empty. First switch on the batch lane: the corpus's 86-, 116- and 236-page Acts would otherwise time out inside the worker's 600-second push window and be parsed again on every redelivery. make batch-job plans and applies the job and records the switch in terraform/lane-switches.mk, so every later plan keeps it. Deploying the services again through the kit gives the worker the job's name and a 60-page inline ceiling; make deploy-services deploys every service, not one, so allow about ten minutes. Then upload the corpus:

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash - the batch lane, then the corpus, from the kit root.
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe the printed/saved evidence for this heading; a zero exit alone is not proof.
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

# Original CLI workflow for step_03_finish_what_make_up_finishes_the_index_wai.
COMMANDS_03 = """cd "${DEMO_ROOT:?Restore ~/rag-env.sh}" &&
gcloud run jobs executions list --job=documind-ingest-batch --region="$REGION" --project="$PROJECT" \\
  --format='table(name,status.completionTime.date("%H:%M"),status.succeededCount,status.failedCount,status.runningCount)' &&
make sources PROJECT="$PROJECT" TENANT_ONLY=acme &&
make dlq PROJECT="$PROJECT"

"""

def step_03_finish_what_make_up_finishes_the_index_wai(session):
    """Run Finish what make up finishes: the index wait, the managed stores and the BigQuery views at this checkpoint.

    Then the documents. Nothing above uploads any, so every store is still empty. First switch on the batch lane: the corpus's 86-, 116- and 236-page Acts would otherwise time out inside the worker's 600-second push window and be parsed again on every redelivery. make batch-job plans and applies the job and records the switch in terraform/lane-switches.mk, so every later plan keeps it. Deploying the services again through the kit gives the worker the job's name and a 60-page inline ceiling; make deploy-services deploys every service, not one, so allow about ten minutes. Then upload the corpus: The upload returns in seconds and the work happens behind it. A short document is parsed, embedded and written inside its own request, within about ten minutes of the upload. A PDF over the ceiling is not parsed there: the worker queues it and starts the batch job itself, one execution for each document it queues, so there is nothing for you to start. On the author's lane on 11 December 2026 the 86- and 116-page Acts took 12 to 19 minutes each, and the 236-page Act about half an hour. When no execution is still running, read the ledger:

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash - once the batch executions have finished: the ledger and the dead letters.
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe the printed/saved evidence for this heading; a zero exit alone is not proof.
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_03)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_59', step_01_finish_what_make_up_finishes_the_index_wai),
        ('source_60', step_02_finish_what_make_up_finishes_the_index_wai),
        ('source_61', step_03_finish_what_make_up_finishes_the_index_wai),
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
