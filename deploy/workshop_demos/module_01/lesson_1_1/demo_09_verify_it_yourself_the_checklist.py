"""Lesson 1.1: Verify it yourself: the checklist

Put the lane back before the pin: the rehearsal amendment from section 5 withdrawn in acme and zeta with make retire (its rows retired, its datapoints and managed copies out, the ledger row withdrawn, the object kept), golden row lk-16 asked again, and the checklist's object at the bucket's root removed.

Run order inside this file:
1. Put the lane back: the rehearsal amendment withdrawn, the root object removed (source window 37)

Prerequisites: demo_08_why_it_is_built_this_way_the_failures_behind_each_rule.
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


# Original CLI workflow for step_01_put_the_lane_back_the_rehearsal_amendment.
COMMANDS_01 = """# the rehearsal amendment, withdrawn in both tenants
make retire PROJECT=$PROJECT SOURCE=acme/gratuity_amendment_2026.md
make retire PROJECT=$PROJECT SOURCE=zeta/gratuity_amendment_2026.md
for T in acme zeta; do
  curl -s "$API/v1/sources?tenant_id=$T" -H "Authorization: Bearer $(tok "$API")" \\
    | python -c "import json,sys; [print(r['name'], r['status']) for r in json.load(sys.stdin)['sources'] if r['name'].endswith('gratuity_amendment_2026.md')]"
done

# golden row lk-16's question: five years again, from the Act
curl -s -X POST $API/v1/query -H "Authorization: Bearer $(tok $API)" -H "Content-Type: application/json" \\
  -d '{"query":"After how many years of continuous service does gratuity become payable?","tenant_id":"acme","stream":false}' \\
  | python -c "import json,sys; j=json.load(sys.stdin); f={c['source_uri'].split('/')[-1] for c in j['citations']}; print(j['answer'][:120]); print('cites the Act:', 'payment_of_gratuity_act_1972.pdf' in f, '| cites the amendment:', 'gratuity_amendment_2026.md' in f)"

# the checklist's object at the bucket's root (row 2): nothing there belongs to a tenant
for OBJ in $(gcloud storage ls "gs://$PROJECT-uploads/" | grep -v '/$'); do gcloud storage rm "$OBJ"; done

"""

def step_01_put_the_lane_back_the_rehearsal_amendment(session):
    """Run Put the lane back: the rehearsal amendment withdrawn, the root object removed at this checkpoint.

    Two things from this lesson must not stay. The file from step 5 is a rehearsal, not a real notification: it substitutes "six years" for "five years" in the gratuity rule from 1 October 2026, and while it is current, a gratuity question in either tenant can be answered from it. The question Module 0's smoke asks is golden row lk-16, and lk-16 and jn-10 both expect five years. So withdraw it in both tenants with the kit's own target, make retire, which lesson 1.7 takes apart: every current row of the source retired with a thirty-day expiry, its datapoints out of the index, its copies out of the tenant's managed stores, the ledger row set to withdrawn and the fingerprint moved. The object stays in the bucket on purpose, and the nightly walk leaves it there. The object from checklist row 2 has no tenant folder, so no tenant owns it; removing it stops nothing already in flight (its message is still refused twelve times and then waits in the dead-letter queue lesson 1.5 reads), but it leaves nothing at the bucket's root.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT, before the pin back (two withdrawals, two reads, one question, the root object).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: {"event": "reconcile_withdrawn", "gcs_uri": "gs://documind-ai-YOUR-ID-uploads/acme/gratuity_amendment_2026.md", "fingerprint": "...", "retired_doc_keys": ["acme_5b62d236d87a..."], "retired_ids": ["acme:5b62d236d87a...#0", "acme:5b62d236d87a...#1", "acme:5b62d236d87a...#2"], "retired_chunks": 3, "datapoints_removed": 3, "note": "a tombstone: the object is kept and nothing automatic re-ingests it; make restore SOURCE= does"}
    {"event": "reconcile_withdrawn", "gcs_uri": "gs://documind-ai-YOUR-ID-uploads/zeta/gratuity_amendment_2026.md", "fingerprint": "...", "retired_doc_keys": ["zeta_5b62d236d87a..."], "retired_ids": ["zeta:5b62d236d87a...#0", "zeta:5b62d236d87a...#1", "zeta:5b62d236d87a...#2"]
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_37', step_01_put_the_lane_back_the_rehearsal_amendment),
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
