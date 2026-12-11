"""Lesson 1.8: Verify the story, clean up and restore the original backend

Only after the optional module smoke of section 11: delete its fixture, acme/smoke_note.md, and let the walk retire it, checked as the one repair before the apply. Not make retire: a withdrawn source refuses its own bytes, and lesson 3.4 uploads this fixture again.

Run order inside this file:
1. Take out what the chapter put in (source window 47)

Prerequisites: demo_08_restore_the_exact_bytes_and_prove_reuse.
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


# Original CLI workflow for step_01_take_out_what_the_chapter_put_in.
COMMANDS_01 = """gcloud storage rm "gs://$PROJECT-uploads/acme/smoke_note.md" &&
  ch44_plan retire acme/smoke_note.md &&
  make reconcile PROJECT="$PROJECT" TENANT_ONLY=acme APPLY=1 &&
  ch44_plan clean

"""

def step_01_take_out_what_the_chapter_put_in(session):
    """Run Take out what the chapter put in at this checkpoint.

    Each run of this chapter leaves one document in acme, acme/lesson44_<run-id>.md: indexed, in the bucket, copied into acme's managed stores, and carried by every later walk. A rerun leaves another beside it. The block withdraws every such document the ledger still calls indexed, this run's and any earlier run's, with lesson 1.7's make retire (the rows retired, the datapoints and the managed copies out, the ledger row withdrawn), deletes every such object, and plans the walk once more, read-only. It needs only the shell setup, so it also clears a stopped run's fixture before a new run's step 3. A withdrawn row whose object is gone is not drift: the plan names it and leaves it, as it names lesson 1.1's withdrawn amendment, whose object stays. If you ran step 11, its smoke left its own fixture current as well: acme/smoke_note.md, version 1 of the warehouse note. Take it out the way the main demonstration did, by deleting the object and letting the walk retire the source, and not with make retire: a withdrawn source refuses its own bytes, and lesson 3.4 uploads this fixture's two versions under the same name again. A retired source takes them back, reactivated inside the thirty days or indexed afresh after them.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — only if you ran step 11: the smoke's fixture out of the bucket, then the walk retires it (exactly that one repair, checked before the apply).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: Removing gs://documind-ai-YOUR-ID-uploads/acme/smoke_note.md...
    ...
    {"reconcile": "retire", "name": "acme/smoke_note.md", "why": "gone from the bucket"}
    ...
    Checkpoint passed: retire
    ...
    {"event": "reconcile_retired", "gcs_uri": "gs://documind-ai-YOUR-ID-uploads/acme/smoke_note.md", "retired_doc_keys": ["acme_111510fcf0a6..."], "retired_ids": ["acme:111510fcf0a6...#0", "acme:111510fcf0a6...#1", "acme:111510fcf0a6...#2"], "retired_chunks": 3, "datapoints_removed": 3}
    ...
    Checkpoint passed: clean
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_47', step_01_take_out_what_the_chapter_put_in),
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
