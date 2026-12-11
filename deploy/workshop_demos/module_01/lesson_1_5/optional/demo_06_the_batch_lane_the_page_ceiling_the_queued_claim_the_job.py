"""Lesson 1.5: The batch lane: the page ceiling, the queued claim, the job

Optional, and it costs money (the page's own box): join the CGST and IT Acts into a 270-page PDF and upload it to acme. The worker queues it for the batch lane. Where the batch job is declared, as Module 0 declares it, it parses all 270 pages at once: about Rs 34 on the OCR processor or Rs 230 on the Layout Parser, plus embeddings. The second function waits for the job, withdraws the bundle and deletes every generation of its object, so no duplicate of the two Acts stays in acme. Decide before you run it.

Run order inside this file:
1. Read the lane, Rs 0 (source window 34)
2. Read the lane, Rs 0 (source window 36)

Prerequisites: demo_06_the_batch_lane_the_page_ceiling_the_queued_claim_the_job.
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


# Original CLI workflow for step_01_read_the_lane_rs_0.
COMMANDS_01 = """python - <<'PY'
from pypdf import PdfReader, PdfWriter
w = PdfWriter()
for path in ("evals/corpus/acme/cgst_act_2017.pdf", "evals/corpus/acme/it_act_2000.pdf"):
    for page in PdfReader(path).pages:
        w.add_page(page)
with open("/tmp/cgst_it_bundle.pdf", "wb") as f:
    w.write(f)
print("bundle pages:", len(PdfReader("/tmp/cgst_it_bundle.pdf").pages))
PY

SINCE="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
gcloud storage cp /tmp/cgst_it_bundle.pdf "gs://$PROJECT-uploads/acme/cgst_it_bundle.pdf"
for i in $(seq 1 30); do sleep 10
  LINE="$(gcloud logging read "resource.type=\\"cloud_run_revision\\" AND resource.labels.service_name=\\"documind-ingest\\" AND jsonPayload.event=\\"ingest_queued_batch\\" AND timestamp>=\\"$SINCE\\"" \\
    --project "$PROJECT" --limit 1 --format='value(jsonPayload.pages,jsonPayload.consumer)')"
  [ -n "$LINE" ] && { echo ">> queued: pages, consumer: $LINE"; break; }
done
make queued PROJECT=$PROJECT

"""

def step_01_read_the_lane_rs_0(session):
    """Run Read the lane, Rs 0 at this checkpoint.

    The job keeps its own log. Its ingest_ok lines are the documents it indexed, and on your lane those are Module 0's corpus load: the 236-, 116- and 86-page Acts in acme and the 116- and 86-page ones in zeta, each line with lane: batch where the worker's say push. Module 0's corpus load already sent five PDFs down this lane. To watch the hand-off as it happens, the drill makes one more: the CGST Act (236 pages) and the IT Act (34) joined with pypdf on your machine, at no cost. Uploading it costs nothing either, and that is the point of the first half: the worker counts 270 pages, writes the queued claim, answers 200, and no page has been sent to Document AI. The second half is where the money goes. With the job declared, as on your lane, the worker starts it at once and it parses all 270 pages: about Rs 34 on the OCR processor, about Rs 230 on the Layout Parser (at the list prices lesson 1.2 quoted and Rs 85 to the dollar), plus a few rupees of embeddings for roughly six hundred windows. On a lane without the job, the claim simply waits, and make queued shows it. Either way the bundle is a second copy of two Acts acme already holds, so the drill ends by taking it out again, with the block after it. Decide before you upload.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (the join is free; the upload starts the paid parse if the job is declared).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: bundle pages: 270
    >> queued: pages, consumer: 270	documind-ingest-batch started (run requested); the hourly schedule backstops it
    1 queued document(s)
      acme_3ff3f2ac3237...  gs://documind-ai-YOUR-ID-uploads/acme/cgst_it_bundle.pdf  pages=270  generation=1758543112345678
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

# Original CLI workflow for step_02_read_the_lane_rs_0.
COMMANDS_02 = """bundle_cleanup() {
  python - <<'PY' || return
import os, sys, time, warnings
warnings.filterwarnings("ignore", category=UserWarning)
from google.cloud import firestore
db = firestore.Client(project=os.environ["PROJECT"])
uri = f"gs://{os.environ['PROJECT']}-uploads/acme/cgst_it_bundle.pdf"
claims = lambda: {s.id[:17] + "...": (s.to_dict() or {}).get("status") for s in db.collection("documents").where("gcs_uri", "==", uri).stream()}
busy = lambda: bool(os.environ.get("BATCH_JOB")) and bool(set(claims().values()) & {"queued", "processing"})
for _ in range(90):                  # with the job declared: until it has finished with the bundle, 30 minutes at most
    if not busy():
        break
    time.sleep(20)
print("the bundle's claim:", claims() or "none")
sys.exit("STOP: the job is still working on the bundle; run this block again in a few minutes" if busy() else 0)
PY
  local sources
  sources="$(curl -fsS "$API/v1/sources?tenant_id=acme" -H "Authorization: Bearer $(tok "$API")")" || return
  if echo "$sources" | python -c "import json,sys; sys.exit(0 if any(r['name'] == 'acme/cgst_it_bundle.pdf' and r['status'] == 'indexed' for r in json.load(sys.stdin)['sources']) else 1)"; then
    make retire PROJECT=$PROJECT SOURCE=acme/cgst_it_bundle.pdf || return
  fi
  gcloud storage rm --all-versions "gs://$PROJECT-uploads/acme/cgst_it_bundle.pdf" || return
  rm -f /tmp/cgst_it_bundle.pdf
  make queued PROJECT=$PROJECT
}
bundle_cleanup

"""

def step_02_read_the_lane_rs_0(session):
    """Run Read the lane, Rs 0 at this checkpoint.

    With the job declared, the queue empties within minutes and the worker's usual records appear for the bundle, this time with lane: batch on the ingest_ok line and a batch_run line from the job. Without it, the claim stays queued; make batch-job declares and schedules the job with a plan through make plan's guard, then its apply (keep BATCH_JOB=true on every later make plan or make up, or the guard refuses the plan that would delete the job), and make batch starts a run and waits for it. Then take the bundle out. Left in place, it answers acme's questions as a second copy of the CGST and IT Acts beside the real ones, and on a lane without the job its queued claim waits for the first batch run to index it. The block waits while the job is still busy with the bundle, then withdraws what the job indexed with make retire (lesson 1.7's target: the rows retired, the datapoints and the managed copies out, the ledger row withdrawn) and deletes every generation of the object, so no later event or batch run can read those bytes again. A queued claim on a lane without the job is recorded as gone by the first run that reaches it.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT, only if you uploaded the bundle (waits for the job, withdraws the bundle, deletes its object).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: the bundle's claim: {'acme_3ff3f2ac3237...': 'indexed'}
    {"event": "reconcile_withdrawn", "gcs_uri": "gs://documind-ai-YOUR-ID-uploads/acme/cgst_it_bundle.pdf", "fingerprint": "...", "retired_doc_keys": ["acme_3ff3f2ac3237..."], "retired_ids": ["acme:3ff3f2ac3237...#0", ...], "retired_chunks": N, "datapoints_removed": N, "note": "a tombstone: the object is kept and nothing automatic re-ingests it; make restore SOURCE= does"}
    Removing gs://documind-ai-YOUR-ID-uploads/acme/cgst_it_bundle.pdf#GENERATION...
    0 queued document(s)
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_34', step_01_read_the_lane_rs_0),
        ('source_36', step_02_read_the_lane_rs_0),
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
