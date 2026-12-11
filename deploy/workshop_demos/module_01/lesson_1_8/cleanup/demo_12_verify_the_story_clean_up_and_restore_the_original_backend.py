"""Lesson 1.8: Verify the story, clean up and restore the original backend

At lesson end: Use the state transition and the exact evidence, take out what the chapter put in, then return the tenant to its saved configuration. Before reporting the chapter complete, check the final source and plan. If the optional incomplete-undo variation was run, record its fresh ingestion separately from the successful reuse in step 8. If the audience wants to inspect the fixture or the local original, do it now: the blocks after this one take both away. Each run of this chapter leaves one document in acme, acme/lesson44_<run-id>.md: indexed, in the bucket, copied into acme's managed stores, and carried by every later walk. A rerun leaves another beside it. The block withdraws every such document the ledger still calls indexed, this run's and any earlier run's, with lesson 1.7's make retire (the rows retired, the datapoints and the managed copies out, the ledger row withdrawn), deletes every such object, and plans the walk once more, read-only. It needs only the shell setup, so it also clears a stopped run's fixture before a new run's step 3. A withdrawn row whose object is gone is not drift: the plan names it and leaves it, as it names lesson 1.1's withdrawn amendment, whose object stays. Every state of the fixture reached acme's managed stores: its first ingest copied its text into the RAG Engine corpus and the Vertex AI Search data store, the walk's retirement took it out, the undo put it back, and the clean-up took it out again. A copy that fails is one log line, mirror_failed, never a failed ingest or a failed walk (services/ingest/managed.py), and nothing puts it back on its own: one 429 from RAG Engine once left acme's corpus without its handbook while acme was pinned to it. If the pin step 3 saved is rag_engine, make up's choice, the last block sends acme's questions to that corpus again, so hold both stores against the ledger first. The check only reads. The pin comes from the file step 3 saved before the chapter's first run, so a rerun still restores the pin acme had before it. Then the chapter's local state goes: .lesson44/ holds that file and every run's note, checksum, query and saved responses, and it is an untracked folder in your clone of the kit. Copy anything you want to keep before you run the block.

Run order inside this file:
1. Verify the story, clean up and restore the original backend (source window 44)
2. Take out what the chapter put in (source window 45)
3. Before the pin back: acme's managed stores against the ledger (source window 49)
4. Put the pin back, and the chapter's local state away (source window 53)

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


# Original CLI workflow for step_01_verify_the_story_clean_up_and_restore_the.
COMMANDS_01 = """ch44_source && ch44_plan clean

"""

def step_01_verify_the_story_clean_up_and_restore_the(session):
    """Run Verify the story, clean up and restore the original backend at this checkpoint.

    Use the state transition and the exact evidence, take out what the chapter put in, then return the tenant to its saved configuration. Before reporting the chapter complete, check the final source and plan. If the optional incomplete-undo variation was run, record its fresh ingestion separately from the successful reuse in step 8. If the audience wants to inspect the fixture or the local original, do it now: the blocks after this one take both away.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — the story's last state: the exact source and a clean plan.
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe the printed/saved evidence for this heading; a zero exit alone is not proof.
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

# Original CLI workflow for step_02_take_out_what_the_chapter_put_in.
COMMANDS_02 = """ch44_cleanup() {
  local names s
  names="$(curl -fsS "$API/v1/sources?tenant_id=acme" -H "Authorization: Bearer $(tok "$API")" \\
      | python -c "import json,sys; [print(r['name']) for r in json.load(sys.stdin)['sources'] if r['name'].startswith('acme/lesson44_') and r['status'] == 'indexed']")" || return
  for s in $names; do
    make retire PROJECT="$PROJECT" SOURCE="$s" || return
  done
  for OBJ in $(gcloud storage ls "gs://$PROJECT-uploads/acme/lesson44_*.md" 2>/dev/null); do
    gcloud storage rm "$OBJ" || return
  done
  make -s reconcile PROJECT="$PROJECT" TENANT_ONLY=acme   # -s: the plan's lines, without make's echo of the command
}
ch44_cleanup

"""

def step_02_take_out_what_the_chapter_put_in(session):
    """Run Take out what the chapter put in at this checkpoint.

    Each run of this chapter leaves one document in acme, acme/lesson44_<run-id>.md: indexed, in the bucket, copied into acme's managed stores, and carried by every later walk. A rerun leaves another beside it. The block withdraws every such document the ledger still calls indexed, this run's and any earlier run's, with lesson 1.7's make retire (the rows retired, the datapoints and the managed copies out, the ledger row withdrawn), deletes every such object, and plans the walk once more, read-only. It needs only the shell setup, so it also clears a stopped run's fixture before a new run's step 3. A withdrawn row whose object is gone is not drift: the plan names it and leaves it, as it names lesson 1.1's withdrawn amendment, whose object stays.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (every acme/lesson44_ fixture withdrawn and its object deleted, then a read-only plan).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: {"event": "reconcile_withdrawn", "gcs_uri": "gs://documind-ai-YOUR-ID-uploads/acme/lesson44_RUNID.md", "fingerprint": "...", "retired_doc_keys": ["acme_..."], "retired_ids": ["acme:...#0", ...], "retired_chunks": N, "datapoints_removed": N, "note": "a tombstone: the object is kept and nothing automatic re-ingests it; make restore SOURCE= does"}
    Removing gs://documind-ai-YOUR-ID-uploads/acme/lesson44_RUNID.md...
    {"reconcile": "withdrawn", "name": "acme/gratuity_amendment_2026.md", "why": "withdrawn, object kept"}
    {"reconcile": "withdrawn", "name": "acme/lesson44_RUNID.md", "why": "withdrawn, object gone: make restore needs the bytes uploaded again"}
    {"event": "reconcile_done", "applied": fals
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

# Original CLI workflow for step_03_before_the_pin_back_acme_s_managed_stores.
COMMANDS_03 = """make -s managed-status PROJECT=$PROJECT TENANT_ONLY=acme   # -s: the stores' lines, without make's echo of the command

"""

def step_03_before_the_pin_back_acme_s_managed_stores(session):
    """Run Before the pin back: acme's managed stores against the ledger at this checkpoint.

    Every state of the fixture reached acme's managed stores: its first ingest copied its text into the RAG Engine corpus and the Vertex AI Search data store, the walk's retirement took it out, the undo put it back, and the clean-up took it out again. A copy that fails is one log line, mirror_failed, never a failed ingest or a failed walk (services/ingest/managed.py), and nothing puts it back on its own: one 429 from RAG Engine once left acme's corpus without its handbook while acme was pinned to it. If the pin step 3 saved is rag_engine, make up's choice, the last block sends acme's questions to that corpus again, so hold both stores against the ledger first. The check only reads.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT, before the pin back (read-only).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: {"tenant": "acme", "store": "rag_engine", "ledger_current": 22, "held": 19, "missing": 3, "orphans": 0, "status": "drift", "missing_doc_keys": ["acme_0994e77d2016...", "acme_80403acbbf9b...", "acme_ef63c85dc631..."], "orphan_doc_keys": []}
    {"tenant": "acme", "store": "vertex_search", "ledger_current": 22, "held": 19, "missing": 3, "orphans": 0, "status": "drift", "missing_doc_keys": ["acme_0994e77d2016...", "acme_80403acbbf9b...", "acme_ef63c85dc631..."], "orphan_doc_keys": []}
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_03)

def step_04_put_the_pin_back_and_the_chapter_s_local_s(session):
    """Run Put the pin back, and the chapter's local state away at this checkpoint.

    The pin comes from the file step 3 saved before the chapter's first run, so a rerun still restores the pin acme had before it. Then the chapter's local state goes: .lesson44/ holds that file and every run's note, checksum, query and saved responses, and it is an untracked folder in your clone of the kit. Copy anything you want to keep before you run the block.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — finish the demo: restore the pin saved before it began, then remove the chapter's local state.
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: acme: retrieval_backend=rag_engine
    removed: /home/you/deploy_module_rag/.lesson44
    """
    import os
    from pathlib import Path
    baseline = Path(os.environ.get("DEMO_BASE") or "/nonexistent", "backend-before.txt")
    if not baseline.is_file() or not baseline.read_text().strip():
        print("No saved baseline: the backend was never pinned in this run, so there is nothing to restore.")
        session.state["backend_restore_required"] = False
        session.save()
    else:
        session.shell('ch44_restore_backend() {\n  local previous\n  previous="$(cat "$DEMO_BASE/backend-before.txt")" || return\n  case "$previous" in\n    vector|firestore|rag_engine|vertex_search|default) ;;\n    *) echo "STOP: saved backend is missing or invalid."; return 1 ;;\n  esac\n  make tenant-backend PROJECT="$PROJECT" TENANT=acme RETRIEVAL_BACKEND="$previous"\n}\nch44_restore_backend &&\n  rm -rf "${DEMO_BASE:?}" && echo "removed: $DEMO_BASE"')
        session.state["backend_restore_required"] = False
        session.save()

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_44', step_01_verify_the_story_clean_up_and_restore_the),
        ('source_45', step_02_take_out_what_the_chapter_put_in),
        ('source_49', step_03_before_the_pin_back_acme_s_managed_stores),
        ('source_53', step_04_put_the_pin_back_and_the_chapter_s_local_s),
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
