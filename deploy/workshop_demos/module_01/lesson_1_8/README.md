# Lesson 1.8: Restore documents and reconcile index differences

## What to run

Run one complete experiment at a time with the IDE Run/Debug button. Keep the files in the order below; do not use Run All.

The number after `demo_` is the visible HTML section number, not the demo count or Level number. Gaps mean the intervening section is reading/UI-only. Unnumbered HTML setup stays in `setup/prepare.py`. At lesson end, `setup/finish.py` runs the numbered cleanup sections and restores saved settings; completed cleanup sections are skipped.

| HTML section | File | What it demonstrates |
|---|---|---|
| 2 | [demo_02_how_reconciliation_decides.py](demo_02_how_reconciliation_decides.py) | How reconciliation decides |
| 3 | [demo_03_credentials_backend_and_a_clean_baseline.py](demo_03_credentials_backend_and_a_clean_baseline.py) | Credentials, backend and a clean baseline |
| 4 | [demo_04_create_this_chapter_s_note_and_the_checks.py](demo_04_create_this_chapter_s_note_and_the_checks.py) | Create this chapter's note and the checks |
| 5 | [demo_05_prove_the_document_works.py](demo_05_prove_the_document_works.py) | Prove the document works |
| 6 | [demo_06_delete_the_cloud_file_and_show_the_stale_index.py](demo_06_delete_the_cloud_file_and_show_the_stale_index.py) | Delete the cloud file and show the stale index |
| 7 | [demo_07_plan_retirement_apply_it_then_prove_zero_drift.py](demo_07_plan_retirement_apply_it_then_prove_zero_drift.py) | Plan retirement, apply it, then prove zero drift |
| 8 | [demo_08_restore_the_exact_bytes_and_prove_reuse.py](demo_08_restore_the_exact_bytes_and_prove_reuse.py) | Restore the exact bytes and prove reuse |

## Before starting

Select `/home/user/rag-shell-venv/bin/python`. Run `workshop_demos/setup/bootstrap.py` once and edit `workshop_demos/setup/config/settings.local.json`. The helper sets the working directory and resolves project/API settings; terminal exports are unnecessary.

A deployed lane. This lesson creates its own smoke-note fixture and does not depend on ~/lesson34_note.md.

Each demo contains named Python functions in teaching order. Set breakpoints in those functions. Kit CLI operations stay visible as command constants; Python calls use this interpreter. Repeated session, authentication, configuration and command handling live in `workshop_demos/setup/workshop_helpers/`.

## Resume and recovery

Completed functions are saved and skipped when an unfinished demo is run again. A failed/interrupted function may have made partial changes: inspect its attempt under `workshop_demos/results/`, repair the cause, then set `RETRY_FAILED_STEP = True` in that demo to retry only unfinished functions. `REPEAT = True` deliberately replays the entire file. It is not a repair shortcut.

Manual browser actions and long asynchronous waits pause at a named checkpoint. Type `done` only after performing the action. Stopping there retains completed steps so they are not repeated on resume. This acknowledgement alone is not proof that indexing/monitoring succeeded; inspect the following read.

After upgrading from a previous layout, run the lesson's finish file first, then set this lesson number in `workshop_demos/setup/start_new_session.py` and run it. It archives evidence; it does not delete your fixtures. Old progress is never silently treated as completion of the new section files.

## Optional extensions

- [optional/demo_09_watch_an_incomplete_undo_refuse.py](optional/demo_09_watch_an_incomplete_undo_refuse.py) — Run this only after the successful round trip. It deliberately removes one retired row from this chapter's fixture. The worker will not reactivate a partial version. It compares the retained row count with the claim's count and checks the age of retirement. A shortfall or a closed window emits reactivate_incomplete, leaves the incomplete undo unapplied, and sends the document through fresh ingestion. This variation deletes a retired fixture row; it is separate from the main demonstration and from unrelated tenant documents. The worker will not reactivate a partial version. It compares the retained row count with the claim's count and checks the age of retirement. A shortfall or a closed window emits reactivate_incomplete, leaves the incomplete undo unapplied, and sends the document through fresh ingestion. This variation deletes a retired fixture row; it is separate from the main demonstration and from unrelated tenant documents. Checkpoint: a reactivate_incomplete event explains the shortfall, followed by fresh ingest_ok; the restored source and answer are valid again. The reused-N/embedded-0 checkpoint belongs to the successful undo in step 8, not this fault. The strict generation filter may exclude reactivate_incomplete because that event is emitted by the lower-level undo function; use the read below to see it for this version and time window.
- [optional/demo_10_the_nightly_job_the_number_it_ends_on_and_the_lane_older_than_the_ledger.py](optional/demo_10_the_nightly_job_the_number_it_ends_on_and_the_lane_older_than_the_ledger.py) — Read the deployed job and backfill plan
- [optional/demo_11_run_the_broader_module_validation_separately.py](optional/demo_11_run_the_broader_module_validation_separately.py) — The reindex smoke tests a different fixture and a wider lifecycle; it is not the proof of this chapter's deletion repair. make smoke-reindex uploads the kit's version 1 and version 2 under its own name, checks carry-over and reactivation, and asks the smoke-lantern question. Existing copies of that fact can affect the answer checks. Rehearse this separately, inspect its citations and fixture state, and report its actual pass/fail result. Do not replace the exact source and generation checks above with a green answer from this other note.
- [optional/demo_12_verify_the_story_clean_up_and_restore_the_original_backend.py](optional/demo_12_verify_the_story_clean_up_and_restore_the_original_backend.py) — Only after the optional module smoke of section 11: delete its fixture, acme/smoke_note.md, and let the walk retire it, checked as the one repair before the apply. Not make retire: a withdrawn source refuses its own bytes, and lesson 3.4 uploads this fixture again.

## Conditional recovery

- [recovery/demo_08_restore_the_exact_bytes_and_prove_reuse.py](recovery/demo_08_restore_the_exact_bytes_and_prove_reuse.py) — You have shown a working document, a stale index, a planned repair, consistent absence, and a verified return. Steps 9 to 11 are separate extensions. Finish with step 12 even if you skip them: it restores the backend pin saved before the demonstration. Load this run's saved session variables first. Recover the exact generation named in its source ledger, then verify the content hash before writing the local file. Do not invent replacement text and expect a same-version reactivation. If the recorded generation is no longer retained, stop and inspect version recovery options; this path cannot reconstruct deleted bytes.
- [recovery/demo_11_run_the_broader_module_validation_separately.py](recovery/demo_11_run_the_broader_module_validation_separately.py) — The smoke leaves its own fixture indexed, acme/smoke_note.md, until step 12 takes it out. That does not demonstrate that $SOURCE was retired or restored. Count embedding work from the worker's actual events; a refused undo can require fresh embeddings, while a successful reactivation reuses retained vectors. Two causes, told apart by one log read. A kit older than 23 September 2026 waits for a worker line carrying jsonPayload.tenant, and the line the worker writes for the unchanged fixture bytes, ingest_duplicate, carries only the document key, so the smoke waits its five minutes for a match that cannot come. The setup block pulls the latest kit every session; on a clone, one pull is the fix, after putting back any copy of the smoke file made by hand, and the count on the second line must be at least 1 afterwards. If the read shows nothing at all, the event never reached the worker, and the push subscription's endpoint is the place to look: it must be the worker's URL. Two causes, told apart by one log read. A kit older than 23 September 2026 waits for a worker line carrying jsonPayload.tenant, and the line the worker writes for the unchanged fixture bytes, ingest_duplicate, carries only the document key, so the smoke waits its five minutes for a match that cannot come. The setup block pulls the latest kit every session; on a clone, one pull is the fix, after putting back any copy of the smoke file made by hand, and the count on the second line must be at least 1 afterwards. If the read shows nothing at all, the event never reached the worker, and the push subscription's endpoint is the place to look: it must be the worker's URL. The check wants the answer to say bay 7 and not bay 4. Lesson 1.4's note, acme/smoke_note_v1.md, which lesson 1.7 restored, carries the same clause with bay 4 and no date, so with it current the model reads two sources that disagree; rule six tells it to follow the dated one and say from when it applies, and an answer that mentions the old bay fails the check although it is right. Withdraw the note for the smoke and restore it after: both are the kit's own targets from lesson 1.7, and the restore embeds nothing.
- [recovery/demo_12_verify_the_story_clean_up_and_restore_the_original_backend.py](recovery/demo_12_verify_the_story_clean_up_and_restore_the_original_backend.py) — Every state of the fixture reached acme's managed stores: its first ingest copied its text into the RAG Engine corpus and the Vertex AI Search data store, the walk's retirement took it out, the undo put it back, and the clean-up took it out again. A copy that fails is one log line, mirror_failed, never a failed ingest or a failed walk (services/ingest/managed.py), and nothing puts it back on its own: one 429 from RAG Engine once left acme's corpus without its handbook while acme was pinned to it. If the pin step 3 saved is rag_engine, make up's choice, the last block sends acme's questions to that corpus again, so hold both stores against the ledger first. The check only reads. Read drift with care. The check holds each store against every version the ledger calls current, and the mirror copies text only, so the corpus's 3 pictures are missing from both stores for good (lesson 7.3 shows why). The stores are whole when missing is 3, the keys it lists are the pictures' above, and orphans is 0; a fixture still listed among the orphans is a copy the clean-up's delete did not reach. A larger missing is a text version a store lacks: the block below uploads every such version through the worker's own mirror, counts the pictures it leaves, and reads the stores again. A Vertex AI Search import takes minutes, so a version missing from vertex_search alone just after a change may still be on its way: read the stores again a few minutes later before you sync. orphans above 0 is the other kind of drift, a version a store still holds after the ledger stopped calling it current; make managed-sync removes nothing, so leave acme on the kit's own index until lesson 7.3.

## Finish and restore

- [cleanup/demo_12_verify_the_story_clean_up_and_restore_the_original_backend.py](cleanup/demo_12_verify_the_story_clean_up_and_restore_the_original_backend.py) — At lesson end: Use the state transition and the exact evidence, take out what the chapter put in, then return the tenant to its saved configuration. Before reporting the chapter complete, check the final source and plan. If the optional incomplete-undo variation was run, record its fresh ingestion separately from the successful reuse in step 8. If the audience wants to inspect the fixture or the local original, do it now: the blocks after this one take both away. Each run of this chapter leaves one document in acme, acme/lesson44_<run-id>.md: indexed, in the bucket, copied into acme's managed stores, and carried by every later walk. A rerun leaves another beside it. The block withdraws every such document the ledger still calls indexed, this run's and any earlier run's, with lesson 1.7's make retire (the rows retired, the datapoints and the managed copies out, the ledger row withdrawn), deletes every such object, and plans the walk once more, read-only. It needs only the shell setup, so it also clears a stopped run's fixture before a new run's step 3. A withdrawn row whose object is gone is not drift: the plan names it and leaves it, as it names lesson 1.1's withdrawn amendment, whose object stays. Every state of the fixture reached acme's managed stores: its first ingest copied its text into the RAG Engine corpus and the Vertex AI Search data store, the walk's retirement took it out, the undo put it back, and the clean-up took it out again. A copy that fails is one log line, mirror_failed, never a failed ingest or a failed walk (services/ingest/managed.py), and nothing puts it back on its own: one 429 from RAG Engine once left acme's corpus without its handbook while acme was pinned to it. If the pin step 3 saved is rag_engine, make up's choice, the last block sends acme's questions to that corpus again, so hold both stores against the ledger first. The check only reads. The pin comes from the file step 3 saved before the chapter's first run, so a rerun still restores the pin acme had before it. Then the chapter's local state goes: .lesson44/ holds that file and every run's note, checksum, query and saved responses, and it is an untracked folder in your clone of the kit. Copy anything you want to keep before you run the block.
- [setup/finish.py](setup/finish.py) — Run the listed cleanup sections in order, even after a failure; retain evidence and restore saved settings.

## Functions, observations and effects

The numbered functions below correspond to the source examples. Numerical sample output is illustrative. These files have offline/source checks; live IAM, ingestion, model output and deployed resources must be verified in your workstation.

### demo_02_how_reconciliation_decides.py

Explain the page's two-PDF illustration. Reconciliation leaves the matching queued generation to the batch lane; only the new Act contributes to drift. Reproduce the five default widget documents before exploring its known-bytes and queued variations. The real plan(), decide_bytes() and drift_of() functions make the decisions.

**`step_01_how_do_we_know_a_pdf_is_queued(session)` — How reconciliation decides / How do we know a PDF is queued?**

Explain the page's two-PDF illustration. Reconciliation leaves the matching queued generation to the batch lane; only the new Act contributes to drift.

Operation: Python — simulated facts, actual kit planner; no network.

Expected shape, not a promised result:

```text
reingest 1, queued 1, drift 1; applied false
```

**`step_02_explore_a_different_bucket_and_ledger(session)` — How reconciliation decides / Explore a different bucket and ledger**

Reproduce the five default widget documents before exploring its known-bytes and queued variations. The real plan(), decide_bytes() and drift_of() functions make the decisions.

Operation: Python — simulated facts, actual kit planner; no network.

Expected shape, not a promised result:

```text
ok 1, retire 1, touch 1, reingest 1, withdrawn 1; drift 2
```

### demo_03_credentials_backend_and_a_clean_baseline.py

Do this before presenting. Stop at an error; do not paste the next stage until its checkpoint passes. Use the same operator shell and virtual environment throughout. Create a chapter directory before changing the backend, save acme's original pin, and run the offline planner check. The pin is saved once, under .lesson44/ in the kit: a second run of this block keeps the first value, because by then acme reads vector, the pin this block itself sets, and step 12 must put back the one acme had before the chapter. Everything here is local demo state; keep it out of commits, and step 12 removes it.

**`step_01_credentials_backend_and_a_clean_baseline(session)` — Credentials, backend and a clean baseline / Credentials, backend and a clean baseline**

Do this before presenting. Stop at an error; do not paste the next stage until its checkpoint passes. Use the same operator shell and virtual environment throughout. Create a chapter directory before changing the backend, save acme's original pin, and run the offline planner check. The pin is saved once, under .lesson44/ in the kit: a second run of this block keeps the first value, because by then acme reads vector, the pin this block itself sets, and step 12 must put back the one acme had before the chapter. Everything here is local demo state; keep it out of commits, and step 12 removes it.

Operation: bash — run in the operator shell, in $DEMO_ROOT; prepare once per demonstration.

IDE adaptation: Persist that backend cleanup is required even if baseline preparation fails.

### demo_04_create_this_chapter_s_note_and_the_checks.py

A fresh name, a new fact and an unchanged local copy remove the dependencies on earlier lessons. This chapter does not use ~/lesson34_note.md or the smoke-lantern question. Another smoke note may still answer that question even after one copy is retired. Our primary checks are the exact source name, its object generation and its citation; a bare answerable True is insufficient. The helper block is preparation, not a slide to type live. It stops on failed uploads, polls the exact source and generation, checks citations, and refuses to apply an unexplained tenant-wide plan: ch44_plan retire wants exactly one retirement, of this run's fixture unless a second argument names another source. The log filter includes both the version key and generation, so another acme upload cannot satisfy the wait. To resume after reopening a shell, first run the shared shell setup, then source this directory's session.env and helpers.sh; do not create a new note midway through a restore.

**`step_01_create_this_chapter_s_note_and_the_checks(session)` — Create this chapter's note and the checks / Create this chapter's note and the checks**

A fresh name, a new fact and an unchanged local copy remove the dependencies on earlier lessons. This chapter does not use ~/lesson34_note.md or the smoke-lantern question. Another smoke note may still answer that question even after one copy is retired. Our primary checks are the exact source name, its object generation and its citation; a bare answerable True is insufficient.

Operation: bash — run once; keep the note and its checksum unchanged.

**`step_02_load_the_checks_once(session)` — Create this chapter's note and the checks / Load the checks once**

The helper block is preparation, not a slide to type live. It stops on failed uploads, polls the exact source and generation, checks citations, and refuses to apply an unexplained tenant-wide plan: ch44_plan retire wants exactly one retirement, of this run's fixture unless a second argument names another source. The log filter includes both the version key and generation, so another acme upload cannot satisfy the wait. To resume after reopening a shell, first run the shared shell setup, then source this directory's session.env and helpers.sh; do not create a new note midway through a restore.

Operation: bash — save and load the chapter checks; no cloud writes in this block.

### demo_05_prove_the_document_works.py

Show the source ledger in the UI and the same source's evidence from the API. On the Documents page, use Refresh indexing status and find the exact lesson44_<run-id>.md row. The first upload may need time for the worker and retrieval tier to catch up. The pin is cached for about a minute; the answer's stages prove which backend actually served it. On the Documents page, use Refresh indexing status and find the exact lesson44_<run-id>.md row. The first upload may need time for the worker and retrieval tier to catch up. The pin is cached for about a minute; the answer's stages prove which backend actually served it. Checkpoint: source indexed at this upload's generation, a cited answer naming locker Q7 in Jaipur, and no pending repair. If the source is indexed but the query has not caught up, repeat ch44_ask present and inspect its evidence; do not upload again merely to wait.

**`step_01_prove_the_document_works(session)` — Prove the document works / Prove the document works**

Show the source ledger in the UI and the same source's evidence from the API. On the Documents page, use Refresh indexing status and find the exact lesson44_<run-id>.md row. The first upload may need time for the worker and retrieval tier to catch up. The pin is cached for about a minute; the answer's stages prove which backend actually served it.

Operation: bash — upload, wait for this generation, then ask and record N.

**`step_02_prove_the_document_works(session)` — Prove the document works / Prove the document works**

On the Documents page, use Refresh indexing status and find the exact lesson44_<run-id>.md row. The first upload may need time for the worker and retrieval tier to catch up. The pin is cached for about a minute; the answer's stages prove which backend actually served it. Checkpoint: source indexed at this upload's generation, a cited answer naming locker Q7 in Jaipur, and no pending repair. If the source is indexed but the query has not caught up, repeat ch44_ask present and inspect its evidence; do not upload again merely to wait.

Operation: bash — after the checkpoint passes, save the observed chunk count.

### demo_06_delete_the_cloud_file_and_show_the_stale_index.py

The local original stays safe. Delete only this demonstration's live object.

**`step_01_delete_the_cloud_file_and_show_the_stale_i(session)` — Delete the cloud file and show the stale index / Delete the cloud file and show the stale index**

The local original stays safe. Delete only this demonstration's live object.

Operation: bash — check the backup before deleting; observe before running reconciliation.

### demo_07_plan_retirement_apply_it_then_prove_zero_drift.py

Keep preview, mutation and verification as three visible operations. Keep preview, mutation and verification as three visible operations. The action must be retire for $SOURCE, with reason gone from the bucket, applied: false and drift 1. A plan is evidence, not a repair. Pause other uploads during the demonstration; the kit's apply does not execute a saved, source-scoped plan. The code that applies the plan

**`step_01_plan_retirement_apply_it_then_prove_zero_d(session)` — Plan retirement, apply it, then prove zero drift / Plan retirement, apply it, then prove zero drift**

Keep preview, mutation and verification as three visible operations.

Operation: bash — read-only: require exactly one repair, for this fixture.

**`step_02_plan_retirement_apply_it_then_prove_zero_d(session)` — Plan retirement, apply it, then prove zero drift / Plan retirement, apply it, then prove zero drift**

Keep preview, mutation and verification as three visible operations. The action must be retire for $SOURCE, with reason gone from the bucket, applied: false and drift 1. A plan is evidence, not a repair. Pause other uploads during the demonstration; the kit's apply does not execute a saved, source-scoped plan.

Operation: bash — recheck immediately before the tenant-wide apply.

**`step_03_the_code_that_applies_the_plan(session)` — Plan retirement, apply it, then prove zero drift / The code that applies the plan**

The code that applies the plan

Operation: bash — verify retirement, citations and the next read-only plan.

### demo_08_restore_the_exact_bytes_and_prove_reuse.py

A new upload generation, the same content hash, and the worker's verified reactivation. The checksum must still match. Changing the memo, adding today's date, or replacing it with a base smoke fixture creates different bytes and does not demonstrate the same-version undo. Keep the same object name too.

**`step_01_restore_the_exact_bytes_and_prove_reuse(session)` — Restore the exact bytes and prove reuse / Restore the exact bytes and prove reuse**

A new upload generation, the same content hash, and the worker's verified reactivation. The checksum must still match. Changing the memo, adding today's date, or replacing it with a base smoke fixture creates different bytes and does not demonstrate the same-version undo. Keep the same object name too.

Operation: bash — upload only if the original checksum still passes; wait for the new generation.

**`step_02_restore_the_exact_bytes_and_prove_reuse(session)` — Restore the exact bytes and prove reuse / Restore the exact bytes and prove reuse**

A new upload generation, the same content hash, and the worker's verified reactivation. The checksum must still match. Changing the memo, adding today's date, or replacing it with a base smoke fixture creates different bytes and does not demonstrate the same-version undo. Keep the same object name too.

Operation: bash — show this upload's event, restored citation and clean plan.

### recovery/demo_08_restore_the_exact_bytes_and_prove_reuse.py

You have shown a working document, a stale index, a planned repair, consistent absence, and a verified return. Steps 9 to 11 are separate extensions. Finish with step 12 even if you skip them: it restores the backend pin saved before the demonstration. Load this run's saved session variables first. Recover the exact generation named in its source ledger, then verify the content hash before writing the local file. Do not invent replacement text and expect a same-version reactivation. If the recorded generation is no longer retained, stop and inspect version recovery options; this path cannot reconstruct deleted bytes.

**`step_01_why_the_undo_counts_first(session)` — Restore the exact bytes and prove reuse / Why the undo counts first**

You have shown a working document, a stale index, a planned repair, consistent absence, and a verified return. Steps 9 to 11 are separate extensions. Finish with step 12 even if you skip them: it restores the backend pin saved before the demonstration. Load this run's saved session variables first. Recover the exact generation named in its source ledger, then verify the content hash before writing the local file. Do not invent replacement text and expect a same-version reactivation. If the recorded generation is no longer retained, stop and inspect version recovery options; this path cannot reconstruct deleted bytes.

Operation: bash — read the retained version; this writes only the verified local backup.

### optional/demo_09_watch_an_incomplete_undo_refuse.py

Run this only after the successful round trip. It deliberately removes one retired row from this chapter's fixture. The worker will not reactivate a partial version. It compares the retained row count with the claim's count and checks the age of retirement. A shortfall or a closed window emits reactivate_incomplete, leaves the incomplete undo unapplied, and sends the document through fresh ingestion. This variation deletes a retired fixture row; it is separate from the main demonstration and from unrelated tenant documents. The worker will not reactivate a partial version. It compares the retained row count with the claim's count and checks the age of retirement. A shortfall or a closed window emits reactivate_incomplete, leaves the incomplete undo unapplied, and sends the document through fresh ingestion. This variation deletes a retired fixture row; it is separate from the main demonstration and from unrelated tenant documents. Checkpoint: a reactivate_incomplete event explains the shortfall, followed by fresh ingest_ok; the restored source and answer are valid again. The reused-N/embedded-0 checkpoint belongs to the successful undo in step 8, not this fault. The strict generation filter may exclude reactivate_incomplete because that event is emitted by the lower-level undo function; use the read below to see it for this version and time window.

**`step_01_watch_an_incomplete_undo_refuse(session)` — Watch an incomplete undo refuse / Watch an incomplete undo refuse**

Run this only after the successful round trip. It deliberately removes one retired row from this chapter's fixture. The worker will not reactivate a partial version. It compares the retained row count with the claim's count and checks the age of retirement. A shortfall or a closed window emits reactivate_incomplete, leaves the incomplete undo unapplied, and sends the document through fresh ingestion. This variation deletes a retired fixture row; it is separate from the main demonstration and from unrelated tenant documents.

Operation: bash — retire the fixture again; require the exact one-item plan.

**`step_02_watch_an_incomplete_undo_refuse(session)` — Watch an incomplete undo refuse / Watch an incomplete undo refuse**

Run this only after the successful round trip. It deliberately removes one retired row from this chapter's fixture. The worker will not reactivate a partial version. It compares the retained row count with the claim's count and checks the age of retirement. A shortfall or a closed window emits reactivate_incomplete, leaves the incomplete undo unapplied, and sends the document through fresh ingestion. This variation deletes a retired fixture row; it is separate from the main demonstration and from unrelated tenant documents.

Operation: bash — optional deliberate fault: remove one verified retired row of this fixture.

**`step_03_watch_an_incomplete_undo_refuse(session)` — Watch an incomplete undo refuse / Watch an incomplete undo refuse**

Run this only after the successful round trip. It deliberately removes one retired row from this chapter's fixture. The worker will not reactivate a partial version. It compares the retained row count with the claim's count and checks the age of retirement. A shortfall or a closed window emits reactivate_incomplete, leaves the incomplete undo unapplied, and sends the document through fresh ingestion. This variation deletes a retired fixture row; it is separate from the main demonstration and from unrelated tenant documents.

Operation: bash — return the same bytes, then inspect the refused undo and fresh ingestion.

**`step_04_watch_an_incomplete_undo_refuse(session)` — Watch an incomplete undo refuse / Watch an incomplete undo refuse**

The worker will not reactivate a partial version. It compares the retained row count with the claim's count and checks the age of retirement. A shortfall or a closed window emits reactivate_incomplete, leaves the incomplete undo unapplied, and sends the document through fresh ingestion. This variation deletes a retired fixture row; it is separate from the main demonstration and from unrelated tenant documents. Checkpoint: a reactivate_incomplete event explains the shortfall, followed by fresh ingest_ok; the restored source and answer are valid again. The reused-N/embedded-0 checkpoint belongs to the successful undo in step 8, not this fault. The strict generation filter may exclude reactivate_incomplete because that event is emitted by the lower-level undo function; use the read below to see it for this version and time window.

Operation: bash — read the undo refusal for this version; no cloud writes.

### optional/demo_10_the_nightly_job_the_number_it_ends_on_and_the_lane_older_than_the_ledger.py

Read the deployed job and backfill plan

**`step_01_read_the_deployed_job_and_backfill_plan(session)` — The nightly job, the number it ends on, and the lane older than the ledger / Read the deployed job and backfill plan**

Read the deployed job and backfill plan

Operation: bash — run in the operator shell, in $DEMO_ROOT (all read-only; the backfill is printed, not applied).

Expected shape, not a promised result:

```text
no nightly job on this lane: make reconcile-job declares and schedules it (RECONCILE_JOB=true, a Terraform plan and apply)
no schedule either: make reconcile from a shell is the walk until then
{"event": "reconcile_backfill", "chunks": 0, "sources": N, "applied": false}

documind-reconcile
30 23 * * *	Asia/Kolkata	ENABLED
{"event": "reconcile_backfill", "chunks": 0, "sources": N, "applied": false}
```

### optional/demo_11_run_the_broader_module_validation_separately.py

The reindex smoke tests a different fixture and a wider lifecycle; it is not the proof of this chapter's deletion repair. make smoke-reindex uploads the kit's version 1 and version 2 under its own name, checks carry-over and reactivation, and asks the smoke-lantern question. Existing copies of that fact can affect the answer checks. Rehearse this separately, inspect its citations and fixture state, and report its actual pass/fail result. Do not replace the exact source and generation checks above with a green answer from this other note.

**`step_01_run_the_broader_module_validation_separate(session)` — Run the broader module validation separately / Run the broader module validation separately**

The reindex smoke tests a different fixture and a wider lifecycle; it is not the proof of this chapter's deletion repair. make smoke-reindex uploads the kit's version 1 and version 2 under its own name, checks carry-over and reactivation, and asks the smoke-lantern question. Existing copies of that fact can affect the answer checks. Rehearse this separately, inspect its citations and fixture state, and report its actual pass/fail result. Do not replace the exact source and generation checks above with a green answer from this other note.

Operation: bash — optional module smoke; retain its exit status and inspect any failure.

### recovery/demo_11_run_the_broader_module_validation_separately.py

The smoke leaves its own fixture indexed, acme/smoke_note.md, until step 12 takes it out. That does not demonstrate that $SOURCE was retired or restored. Count embedding work from the worker's actual events; a refused undo can require fresh embeddings, while a successful reactivation reuses retained vectors. Two causes, told apart by one log read. A kit older than 23 September 2026 waits for a worker line carrying jsonPayload.tenant, and the line the worker writes for the unchanged fixture bytes, ingest_duplicate, carries only the document key, so the smoke waits its five minutes for a match that cannot come. The setup block pulls the latest kit every session; on a clone, one pull is the fix, after putting back any copy of the smoke file made by hand, and the count on the second line must be at least 1 afterwards. If the read shows nothing at all, the event never reached the worker, and the push subscription's endpoint is the place to look: it must be the worker's URL. Two causes, told apart by one log read. A kit older than 23 September 2026 waits for a worker line carrying jsonPayload.tenant, and the line the worker writes for the unchanged fixture bytes, ingest_duplicate, carries only the document key, so the smoke waits its five minutes for a match that cannot come. The setup block pulls the latest kit every session; on a clone, one pull is the fix, after putting back any copy of the smoke file made by hand, and the count on the second line must be at least 1 afterwards. If the read shows nothing at all, the event never reached the worker, and the push subscription's endpoint is the place to look: it must be the worker's URL. The check wants the answer to say bay 7 and not bay 4. Lesson 1.4's note, acme/smoke_note_v1.md, which lesson 1.7 restored, carries the same clause with bay 4 and no date, so with it current the model reads two sources that disagree; rule six tells it to follow the dated one and say from when it applies, and an answer that mentions the old bay fails the check although it is right. Withdraw the note for the smoke and restore it after: both are the kit's own targets from lesson 1.7, and the restore embeds nothing.

**`step_01_run_the_broader_module_validation_separate(session)` — Run the broader module validation separately / Run the broader module validation separately**

The smoke leaves its own fixture indexed, acme/smoke_note.md, until step 12 takes it out. That does not demonstrate that $SOURCE was retired or restored. Count embedding work from the worker's actual events; a refused undo can require fresh embeddings, while a successful reactivation reuses retained vectors. Two causes, told apart by one log read. A kit older than 23 September 2026 waits for a worker line carrying jsonPayload.tenant, and the line the worker writes for the unchanged fixture bytes, ingest_duplicate, carries only the document key, so the smoke waits its five minutes for a match that cannot come. The setup block pulls the latest kit every session; on a clone, one pull is the fix, after putting back any copy of the smoke file made by hand, and the count on the second line must be at least 1 afterwards. If the read shows nothing at all, the event never reached the worker, and the push subscription's endpoint is the place to look: it must be the worker's URL.

Operation: bash — run in the operator shell, in $DEMO_ROOT (the worker's lines for the smoke's uploads; the kit pulled; the subscription's endpoint).

IDE adaptation: Do not discard local smoke-script edits; a fast-forward update refuses conflicts so they can be inspected.

Expected shape, not a promised result:

```text
2026-09-2xT1x:xx:xx.xxxxxxZ	ingest_duplicate	acme_9c41d0e2b7f5...
1
https://documind-ingest-NUMBER.asia-south1.run.app
```

**`step_02_run_the_broader_module_validation_separate(session)` — Run the broader module validation separately / Run the broader module validation separately**

Two causes, told apart by one log read. A kit older than 23 September 2026 waits for a worker line carrying jsonPayload.tenant, and the line the worker writes for the unchanged fixture bytes, ingest_duplicate, carries only the document key, so the smoke waits its five minutes for a match that cannot come. The setup block pulls the latest kit every session; on a clone, one pull is the fix, after putting back any copy of the smoke file made by hand, and the count on the second line must be at least 1 afterwards. If the read shows nothing at all, the event never reached the worker, and the push subscription's endpoint is the place to look: it must be the worker's URL. The check wants the answer to say bay 7 and not bay 4. Lesson 1.4's note, acme/smoke_note_v1.md, which lesson 1.7 restored, carries the same clause with bay 4 and no date, so with it current the model reads two sources that disagree; rule six tells it to follow the dated one and say from when it applies, and an answer that mentions the old bay fails the check although it is right. Withdraw the note for the smoke and restore it after: both are the kit's own targets from lesson 1.7, and the restore embeds nothing.

Operation: bash — run in the operator shell, in $DEMO_ROOT (the note withdrawn, the smoke, the note restored).

IDE adaptation: Restore the temporarily withdrawn smoke note even when the separate smoke fails.

Expected shape, not a promised result:

```text
{"event": "reconcile_withdrawn", "gcs_uri": "gs://documind-ai-YOUR-ID-uploads/acme/smoke_note_v1.md", ...}
  ...
  6 pass · 0 fail
{"event": "reconcile_restored", "gcs_uri": "gs://documind-ai-YOUR-ID-uploads/acme/smoke_note_v1.md", "generation": "...", ...}
```

### optional/demo_12_verify_the_story_clean_up_and_restore_the_original_backend.py

Only after the optional module smoke of section 11: delete its fixture, acme/smoke_note.md, and let the walk retire it, checked as the one repair before the apply. Not make retire: a withdrawn source refuses its own bytes, and lesson 3.4 uploads this fixture again.

**`step_01_take_out_what_the_chapter_put_in(session)` — Verify the story, clean up and restore the original backend / Take out what the chapter put in**

Each run of this chapter leaves one document in acme, acme/lesson44_<run-id>.md: indexed, in the bucket, copied into acme's managed stores, and carried by every later walk. A rerun leaves another beside it. The block withdraws every such document the ledger still calls indexed, this run's and any earlier run's, with lesson 1.7's make retire (the rows retired, the datapoints and the managed copies out, the ledger row withdrawn), deletes every such object, and plans the walk once more, read-only. It needs only the shell setup, so it also clears a stopped run's fixture before a new run's step 3. A withdrawn row whose object is gone is not drift: the plan names it and leaves it, as it names lesson 1.1's withdrawn amendment, whose object stays. If you ran step 11, its smoke left its own fixture current as well: acme/smoke_note.md, version 1 of the warehouse note. Take it out the way the main demonstration did, by deleting the object and letting the walk retire the source, and not with make retire: a withdrawn source refuses its own bytes, and lesson 3.4 uploads this fixture's two versions under the same name again. A retired source takes them back, reactivated inside the thirty days or indexed afresh after them.

Operation: bash — only if you ran step 11: the smoke's fixture out of the bucket, then the walk retires it (exactly that one repair, checked before the apply).

Expected shape, not a promised result:

```text
Removing gs://documind-ai-YOUR-ID-uploads/acme/smoke_note.md...
...
{"reconcile": "retire", "name": "acme/smoke_note.md", "why": "gone from the bucket"}
...
Checkpoint passed: retire
...
{"event": "reconcile_retired", "gcs_uri": "gs://documind-ai-YOUR-ID-uploads/acme/smoke_note.md", "retired_doc_keys": ["acme_111510fcf0a6..."], "retired_ids": ["acme:111510fcf0a6...#0", "acme:111510fcf0a6...#1", "acme:111510fcf0a6...#2"], "retired_chunks": 3, "datapoints_removed": 3}
...
Checkpoint passed: clean
```

### recovery/demo_12_verify_the_story_clean_up_and_restore_the_original_backend.py

Every state of the fixture reached acme's managed stores: its first ingest copied its text into the RAG Engine corpus and the Vertex AI Search data store, the walk's retirement took it out, the undo put it back, and the clean-up took it out again. A copy that fails is one log line, mirror_failed, never a failed ingest or a failed walk (services/ingest/managed.py), and nothing puts it back on its own: one 429 from RAG Engine once left acme's corpus without its handbook while acme was pinned to it. If the pin step 3 saved is rag_engine, make up's choice, the last block sends acme's questions to that corpus again, so hold both stores against the ledger first. The check only reads. Read drift with care. The check holds each store against every version the ledger calls current, and the mirror copies text only, so the corpus's 3 pictures are missing from both stores for good (lesson 7.3 shows why). The stores are whole when missing is 3, the keys it lists are the pictures' above, and orphans is 0; a fixture still listed among the orphans is a copy the clean-up's delete did not reach. A larger missing is a text version a store lacks: the block below uploads every such version through the worker's own mirror, counts the pictures it leaves, and reads the stores again. A Vertex AI Search import takes minutes, so a version missing from vertex_search alone just after a change may still be on its way: read the stores again a few minutes later before you sync. orphans above 0 is the other kind of drift, a version a store still holds after the ledger stopped calling it current; make managed-sync removes nothing, so leave acme on the kit's own index until lesson 7.3.

**`step_01_before_the_pin_back_acme_s_managed_stores(session)` — Verify the story, clean up and restore the original backend / Before the pin back: acme's managed stores against the ledger**

Every state of the fixture reached acme's managed stores: its first ingest copied its text into the RAG Engine corpus and the Vertex AI Search data store, the walk's retirement took it out, the undo put it back, and the clean-up took it out again. A copy that fails is one log line, mirror_failed, never a failed ingest or a failed walk (services/ingest/managed.py), and nothing puts it back on its own: one 429 from RAG Engine once left acme's corpus without its handbook while acme was pinned to it. If the pin step 3 saved is rag_engine, make up's choice, the last block sends acme's questions to that corpus again, so hold both stores against the ledger first. The check only reads. Read drift with care. The check holds each store against every version the ledger calls current, and the mirror copies text only, so the corpus's 3 pictures are missing from both stores for good (lesson 7.3 shows why). The stores are whole when missing is 3, the keys it lists are the pictures' above, and orphans is 0; a fixture still listed among the orphans is a copy the clean-up's delete did not reach. A larger missing is a text version a store lacks: the block below uploads every such version through the worker's own mirror, counts the pictures it leaves, and reads the stores again. A Vertex AI Search import takes minutes, so a version missing from vertex_search alone just after a change may still be on its way: read the stores again a few minutes later before you sync. orphans above 0 is the other kind of drift, a version a store still holds after the ledger stopped calling it current; make managed-sync removes nothing, so leave acme on the kit's own index until lesson 7.3.

Operation: bash — only if a store is missing more than the pictures (uploads what it lacks, then the check again).

Expected shape, not a promised result:

```text
{"event": "mirror_ok", "store": "rag_engine", "tenant": "acme", "doc_key": "acme_...", "op": "upsert", "result": "projects/NUMBER/locations/us-central1/ragCorpora/.../ragFiles/..."}
{"tenant": "acme", "store": "rag_engine", "missing": 4, "uploaded": 1, "failed_or_not_permitted": [], "pictures": 3}
{"tenant": "acme", "store": "vertex_search", "missing": 3, "uploaded": 0, "failed_or_not_permitted": [], "pictures": 3}
{"tenant": "acme", "store": "rag_engine", "ledger_current": 22, "held": 19, "missing": 3, "orphans": 0, "status": "drift", "missing_doc_keys": ["acme_0994e77d2016...", "acme_80403acbbf9b...", "acme_ef63c85dc631..."], "orphan_doc_keys": []}
{"tenant": "acme", "store": "vertex_search", "ledger_current": 22, "held": 19, "missing": 3, "orphans": 0, "status": "drift", "missing_doc_keys": ["acme_0994e77d2016...", "acme_80403acbbf9b...", "acme_ef63c85dc631..."], "orphan_doc_keys": []}
```

### cleanup/demo_12_verify_the_story_clean_up_and_restore_the_original_backend.py

At lesson end: Use the state transition and the exact evidence, take out what the chapter put in, then return the tenant to its saved configuration. Before reporting the chapter complete, check the final source and plan. If the optional incomplete-undo variation was run, record its fresh ingestion separately from the successful reuse in step 8. If the audience wants to inspect the fixture or the local original, do it now: the blocks after this one take both away. Each run of this chapter leaves one document in acme, acme/lesson44_<run-id>.md: indexed, in the bucket, copied into acme's managed stores, and carried by every later walk. A rerun leaves another beside it. The block withdraws every such document the ledger still calls indexed, this run's and any earlier run's, with lesson 1.7's make retire (the rows retired, the datapoints and the managed copies out, the ledger row withdrawn), deletes every such object, and plans the walk once more, read-only. It needs only the shell setup, so it also clears a stopped run's fixture before a new run's step 3. A withdrawn row whose object is gone is not drift: the plan names it and leaves it, as it names lesson 1.1's withdrawn amendment, whose object stays. Every state of the fixture reached acme's managed stores: its first ingest copied its text into the RAG Engine corpus and the Vertex AI Search data store, the walk's retirement took it out, the undo put it back, and the clean-up took it out again. A copy that fails is one log line, mirror_failed, never a failed ingest or a failed walk (services/ingest/managed.py), and nothing puts it back on its own: one 429 from RAG Engine once left acme's corpus without its handbook while acme was pinned to it. If the pin step 3 saved is rag_engine, make up's choice, the last block sends acme's questions to that corpus again, so hold both stores against the ledger first. The check only reads. The pin comes from the file step 3 saved before the chapter's first run, so a rerun still restores the pin acme had before it. Then the chapter's local state goes: .lesson44/ holds that file and every run's note, checksum, query and saved responses, and it is an untracked folder in your clone of the kit. Copy anything you want to keep before you run the block.

**`step_01_verify_the_story_clean_up_and_restore_the(session)` — Verify the story, clean up and restore the original backend / Verify the story, clean up and restore the original backend**

Use the state transition and the exact evidence, take out what the chapter put in, then return the tenant to its saved configuration. Before reporting the chapter complete, check the final source and plan. If the optional incomplete-undo variation was run, record its fresh ingestion separately from the successful reuse in step 8. If the audience wants to inspect the fixture or the local original, do it now: the blocks after this one take both away.

Operation: bash — the story's last state: the exact source and a clean plan.

**`step_02_take_out_what_the_chapter_put_in(session)` — Verify the story, clean up and restore the original backend / Take out what the chapter put in**

Each run of this chapter leaves one document in acme, acme/lesson44_<run-id>.md: indexed, in the bucket, copied into acme's managed stores, and carried by every later walk. A rerun leaves another beside it. The block withdraws every such document the ledger still calls indexed, this run's and any earlier run's, with lesson 1.7's make retire (the rows retired, the datapoints and the managed copies out, the ledger row withdrawn), deletes every such object, and plans the walk once more, read-only. It needs only the shell setup, so it also clears a stopped run's fixture before a new run's step 3. A withdrawn row whose object is gone is not drift: the plan names it and leaves it, as it names lesson 1.1's withdrawn amendment, whose object stays.

Operation: bash — run in the operator shell, in $DEMO_ROOT (every acme/lesson44_ fixture withdrawn and its object deleted, then a read-only plan).

Expected shape, not a promised result:

```text
{"event": "reconcile_withdrawn", "gcs_uri": "gs://documind-ai-YOUR-ID-uploads/acme/lesson44_RUNID.md", "fingerprint": "...", "retired_doc_keys": ["acme_..."], "retired_ids": ["acme:...#0", ...], "retired_chunks": N, "datapoints_removed": N, "note": "a tombstone: the object is kept and nothing automatic re-ingests it; make restore SOURCE= does"}
Removing gs://documind-ai-YOUR-ID-uploads/acme/lesson44_RUNID.md...
{"reconcile": "withdrawn", "name": "acme/gratuity_amendment_2026.md", "why": "withdrawn, object kept"}
{"reconcile": "withdrawn", "name": "acme/lesson44_RUNID.md", "why": "withdrawn, object gone: make restore needs the bytes uploaded again"}
{"event": "reconcile_done", "applied": false, "retire": 0, "reingest": 0, "backfill": 0, "touch": 0, "ok": 22, "withdrawn": 2, "queued": 0, "drift": 0}
```

**`step_03_before_the_pin_back_acme_s_managed_stores(session)` — Verify the story, clean up and restore the original backend / Before the pin back: acme's managed stores against the ledger**

Every state of the fixture reached acme's managed stores: its first ingest copied its text into the RAG Engine corpus and the Vertex AI Search data store, the walk's retirement took it out, the undo put it back, and the clean-up took it out again. A copy that fails is one log line, mirror_failed, never a failed ingest or a failed walk (services/ingest/managed.py), and nothing puts it back on its own: one 429 from RAG Engine once left acme's corpus without its handbook while acme was pinned to it. If the pin step 3 saved is rag_engine, make up's choice, the last block sends acme's questions to that corpus again, so hold both stores against the ledger first. The check only reads.

Operation: bash — run in the operator shell, in $DEMO_ROOT, before the pin back (read-only).

Expected shape, not a promised result:

```text
{"tenant": "acme", "store": "rag_engine", "ledger_current": 22, "held": 19, "missing": 3, "orphans": 0, "status": "drift", "missing_doc_keys": ["acme_0994e77d2016...", "acme_80403acbbf9b...", "acme_ef63c85dc631..."], "orphan_doc_keys": []}
{"tenant": "acme", "store": "vertex_search", "ledger_current": 22, "held": 19, "missing": 3, "orphans": 0, "status": "drift", "missing_doc_keys": ["acme_0994e77d2016...", "acme_80403acbbf9b...", "acme_ef63c85dc631..."], "orphan_doc_keys": []}
```

**`step_04_put_the_pin_back_and_the_chapter_s_local_s(session)` — Verify the story, clean up and restore the original backend / Put the pin back, and the chapter's local state away**

The pin comes from the file step 3 saved before the chapter's first run, so a rerun still restores the pin acme had before it. Then the chapter's local state goes: .lesson44/ holds that file and every run's note, checksum, query and saved responses, and it is an untracked folder in your clone of the kit. Copy anything you want to keep before you run the block.

Operation: bash — finish the demo: restore the pin saved before it began, then remove the chapter's local state.

IDE adaptation: Restore the backend saved before the chapter's first run, attempted even when an earlier cleanup function failed; the failed function remains a failure. With no saved baseline the pin was never changed, so the restore is skipped and the run can finish.

Expected shape, not a promised result:

```text
acme: retrieval_backend=rag_engine
removed: /home/you/deploy_module_rag/.lesson44
```

### setup/finish.py

Run the listed cleanup sections in order, even after a failure; retain evidence and restore saved settings.

## Source and coverage

[Reading guide](GUIDE.md) retains explanatory prose and UI instructions from the lesson's main page, `Netsetos_GCP_Capstone_1.8_Restore_Reconcile_WIX.html`. All 54 original windows are accounted for in `lesson_map.json`: executable steps, shared setup, or read-only examples. Reviewed source: `20864f903bb640ceaccbf7f1471afd38133c1a40`.

Source line numbers refer to the teaching HTML before generated IDE-link blocks. Use the numbered section anchor/heading to find the example in the rendered page; its link opens this same learner file.
