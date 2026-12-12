# Lesson 1.5: Follow upload events, retries, dead-letter handling and the batch lane

## What to run

Run one complete experiment at a time with the IDE Run/Debug button. Keep the files in the order below; do not use Run All.

The number after `demo_` is the visible HTML section number, not the demo count or Level number. Gaps mean the intervening section is reading/UI-only. Unnumbered HTML setup stays in `setup/prepare.py`. At lesson end, `setup/finish.py` runs the numbered cleanup sections and restores saved settings; completed cleanup sections are skipped.

| HTML section | File | What it demonstrates |
|---|---|---|
| setup | [setup/prepare.py](setup/prepare.py) | Before you run anything: set up the shell |
| 3 | [demo_03_the_plumbing_read_the_notification_the_topic_and_the_subscription_off_your_lane.py](demo_03_the_plumbing_read_the_notification_the_topic_and_the_subscription_off_your_lane.py) | The plumbing: read the notification, the topic and the subscription off your lane |
| 4 | [demo_04_the_verdicts_the_http_code_rule_and_your_last_upload_s_request_log.py](demo_04_the_verdicts_the_http_code_rule_and_your_last_upload_s_request_log.py) | The verdicts: the HTTP-code rule, and your last upload's request log |
| 5 | [demo_05_poison_a_message_that_can_never_succeed_and_the_retries_you_can_watch.py](demo_05_poison_a_message_that_can_never_succeed_and_the_retries_you_can_watch.py) | Poison: a message that can never succeed, and the retries you can watch |
| 6 | [demo_06_the_batch_lane_the_page_ceiling_the_queued_claim_the_job.py](demo_06_the_batch_lane_the_page_ceiling_the_queued_claim_the_job.py) | The batch lane: the page ceiling, the queued claim, the job |
| 7 | [demo_07_dead_letters_reading_the_queue_deciding_cleaning_up.py](demo_07_dead_letters_reading_the_queue_deciding_cleaning_up.py) | Dead letters: reading the queue, deciding, cleaning up |

## Before starting

Select `/home/user/rag-shell-venv/bin/python`. Run `workshop_demos/setup/bootstrap.py` once and edit `workshop_demos/setup/config/settings.local.json`. The helper sets the working directory and resolves project/API settings; terminal exports are unnecessary.

Lesson 1.4's upload evidence; batch-job availability determines whether a large PDF remains queued.

Each demo contains named Python functions in teaching order. Set breakpoints in those functions. Kit CLI operations stay visible as command constants; Python calls use this interpreter. Repeated session, authentication, configuration and command handling live in `workshop_demos/setup/workshop_helpers/`.

## Resume and recovery

Completed functions are saved and skipped when an unfinished demo is run again. A failed/interrupted function may have made partial changes: inspect its attempt under `workshop_demos/results/`, repair the cause, then set `RETRY_FAILED_STEP = True` in that demo to retry only unfinished functions. `REPEAT = True` deliberately replays the entire file. It is not a repair shortcut.

Manual browser actions and long asynchronous waits pause at a named checkpoint. Type `done` only after performing the action. Stopping there retains completed steps so they are not repeated on resume. This acknowledgement alone is not proof that indexing/monitoring succeeded; inspect the following read.

After upgrading from a previous layout, run the lesson's finish file first, then set this lesson number in `workshop_demos/setup/start_new_session.py` and run it. It archives evidence; it does not delete your fixtures. Old progress is never silently treated as completion of the new section files.

## Optional extensions

- [optional/demo_06_the_batch_lane_the_page_ceiling_the_queued_claim_the_job.py](optional/demo_06_the_batch_lane_the_page_ceiling_the_queued_claim_the_job.py) — Optional, and it costs money (the page's own box): join the CGST and IT Acts into a 270-page PDF and upload it to acme. The worker queues it for the batch lane. Where the batch job is declared, as Module 0 declares it, it parses all 270 pages at once: about Rs 34 on the OCR processor or Rs 230 on the Layout Parser, plus embeddings. The second function waits for the job, withdraws the bundle and deletes every generation of its object, so no duplicate of the two Acts stays in acme. Decide before you run it.

## Finish and restore

- [cleanup/demo_07_dead_letters_reading_the_queue_deciding_cleaning_up.py](cleanup/demo_07_dead_letters_reading_the_queue_deciding_cleaning_up.py) — At lesson end: This dead letter deserves the second choice: the object was never meant to be indexed. Acknowledge the message to remove it from the queue, and delete the empty object from the bucket, because an object with no ledger row is exactly what the nightly walk of lesson 1.8 looks for, and it would rewrite the object onto itself and send the same poison round again every night. Both commands change your lane; both act only on the drill's own artefacts.
- [cleanup/demo_09_verify_it_yourself_the_checklist.py](cleanup/demo_09_verify_it_yourself_the_checklist.py) — At lesson end: Step 7 deletes the drill's empty object once its dead letter has landed, about an hour after step 5. If you leave before then, delete it now. The worker refuses the message at the contract and never reads the object, so the retries run to the twelfth and the dead letter lands just the same; but an object with no ledger row is exactly what lesson 1.8's walk plans to rewrite onto itself, and that lesson's clean baseline would refuse to start with it there. The block deletes every drill object still in acme, and nothing else, then lists the batch queue, which should be empty.
- [setup/restore_settings.py](setup/restore_settings.py) — At lesson end: DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. make up pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like acme:acme_497809ff...#rag-532341da71fe, a page of null even for a PDF, and stages.retrieval_backend: rag_engine. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors. The pin back is a separate window on purpose: pasted together with the line above, it would put acme straight back on RAG Engine before the lesson began. Leave it until the lesson's last step is done.
- [setup/finish.py](setup/finish.py) — Run the listed cleanup sections in order, even after a failure; retain evidence and restore saved settings.

## Functions, observations and effects

The numbered functions below correspond to the source examples. Numerical sample output is illustrative. These files have offline/source checks; live IAM, ingestion, model output and deployed resources must be verified in your workstation.

### setup/prepare.py

DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. make up pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like acme:acme_497809ff...#rag-532341da71fe, a page of null even for a PDF, and stages.retrieval_backend: rag_engine. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors. Calls from the shell impersonate documind-ui-sa, the UI's own account, which make roster put on the three golden tenants (acme, zeta, globex). That is why a shell call can name any of the three. otok mints a token for documind-outsider-sa, an account IAM admits into the service and no roster lists. Tokens last about an hour; the functions mint a fresh one on every call. Your browser session is different: IAP signs you in as yourself, and the roster maps your email to exactly one tenant. Keep the two apart in your head; step 3 makes the difference visible. The batch lane is two facts in the worker's environment: BATCH_JOB, the job it starts as it queues a document, and MAX_INLINE_PAGES, the page count above which it queues one. Module 0 declared the job before it loaded the corpus and deployed the worker again, which gave it both. Read them once; step 6 uses them.

**`step_01_which_store_answers_acme_pin_it_to_the_kit(session)` — Before you run anything: set up the shell / Which store answers acme? Pin it to the kit's own index for this lesson**

DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. make up pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like acme:acme_497809ff...#rag-532341da71fe, a page of null even for a PDF, and stages.retrieval_backend: rag_engine. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors.

Operation: bash — run in the operator shell now, before the lesson's first step.

IDE adaptation: Save the actual previous pin before selecting vector; cleanup restores it instead of assuming rag_engine.

Expected shape, not a promised result:

```text
acme: retrieval_backend=vector
```

**`step_02_which_store_answers_acme_pin_it_to_the_kit(session)` — Before you run anything: set up the shell / Which store answers acme? Pin it to the kit's own index for this lesson**

Calls from the shell impersonate documind-ui-sa, the UI's own account, which make roster put on the three golden tenants (acme, zeta, globex). That is why a shell call can name any of the three. otok mints a token for documind-outsider-sa, an account IAM admits into the service and no roster lists. Tokens last about an hour; the functions mint a fresh one on every call. Your browser session is different: IAP signs you in as yourself, and the roster maps your email to exactly one tenant. Keep the two apart in your head; step 3 makes the difference visible. The batch lane is two facts in the worker's environment: BATCH_JOB, the job it starts as it queues a document, and MAX_INLINE_PAGES, the page count above which it queues one. Module 0 declared the job before it loaded the corpus and deployed the worker again, which gave it both. Read them once; step 6 uses them.

Operation: bash — run in the operator shell, once per shell.

Expected shape, not a promised result:

```text
batch job declared: documind-ingest-batch
inline page ceiling: 60
```

### demo_03_the_plumbing_read_the_notification_the_topic_and_the_subscription_off_your_lane.py

Read it off the platform

**`step_01_off_the_platform(session)` — The plumbing: read the notification, the topic and the subscription off your lane / Read it off the platform**

Read it off the platform

Operation: bash — run in the operator shell (all read-only).

Expected shape, not a promised result:

```text
---
event_types:
- OBJECT_FINALIZE
id: '1'
payload_format: JSON_API_V1
topic: //pubsub.googleapis.com/projects/documind-ai-YOUR-ID/topics/documind-ingest
ackDeadlineSeconds: 600
deadLetterPolicy:
  deadLetterTopic: projects/documind-ai-YOUR-ID/topics/documind-ingest-dlq
  maxDeliveryAttempts: 12
pushConfig:
  oidcToken:
    serviceAccountEmail: documind-ingest-sa@documind-ai-YOUR-ID.iam.gserviceaccount.com
  pushEndpoint: https://documind-ingest-NUMBER.asia-south1.run.app
retryPolicy:
  maximumBackoff: 600s
  minimumBackoff: 10s
projects/documind-ai-YOUR-ID/topics/documind-ingest-dlq
spec:
  template:
    metadata:
      annotations:
        autoscaling.knative.dev/maxScale: '30'
        run.googleapis.com/execution-environment: gen2
    spec:
      containerConcurrency: 1
      timeoutSeconds: 600
```

### demo_04_the_verdicts_the_http_code_rule_and_your_last_upload_s_request_log.py

Every delivery writes a request log entry (Cloud Run's, with the status the worker answered and how long it took) and, from the worker, a JSON line with the verdict. The first read below lists the last few POSTs the subscription made to the worker; the second lists the worker's own verdicts for the same window. Your note from lesson 1.4 should be there twice: once as the duplicate the unchanged bytes produced, once as the indexed version.

**`step_01_read_the_two_records_your_1_4_upload_left(session)` — The verdicts: the HTTP-code rule, and your last upload's request log / Read the two records your 1.4 upload left**

Every delivery writes a request log entry (Cloud Run's, with the status the worker answered and how long it took) and, from the worker, a JSON line with the verdict. The first read below lists the last few POSTs the subscription made to the worker; the second lists the worker's own verdicts for the same window. Your note from lesson 1.4 should be there twice: once as the duplicate the unchanged bytes produced, once as the indexed version.

Operation: bash — run in the operator shell (both read-only).

Expected shape, not a promised result:

```text
TIMESTAMP                 REQUEST_METHOD  STATUS  LATENCY
2026-09-22T12:06:41.118Z  POST            200     7.412s
2026-09-22T11:58:07.902Z  POST            200     0.611s
TIMESTAMP                 EVENT             DOC_KEY                 CHUNKS  LANE
2026-09-22T12:06:41.001Z  ingest_ok         acme_9c41d0e2b7f5...    3       push
2026-09-22T11:58:07.844Z  ingest_duplicate  acme_111510fcf0a6...
```

### demo_05_poison_a_message_that_can_never_succeed_and_the_retries_you_can_watch.py

The first block uploads the empty PDF and waits for the worker's first refusal; it prints the validation error the worker logged. Leave a few minutes, then the second block lists every POST the subscription made and every refusal the worker logged since. Note the gaps between the timestamps.

**`step_01_start_the_drill_then_watch_the_first_retri(session)` — Poison: a message that can never succeed, and the retries you can watch / Do it: start the drill, then watch the first retries**

The first block uploads the empty PDF and waits for the worker's first refusal; it prints the validation error the worker logged. Leave a few minutes, then the second block lists every POST the subscription made and every refusal the worker logged since. Note the gaps between the timestamps.

Operation: bash — run in the operator shell, in $DEMO_ROOT (Rs 0).

IDE adaptation: Use a unique saved empty-object name and generation; inspect/acknowledge only its exact dead letter and delete only its owned object. Time-window retry logs alone cannot identify that object.

Expected shape, not a promised result:

```text
>> zero-byte object in: poison-1758542871.pdf
>> the worker refused it (400): 1 validation error for IngestMessage
size
  Input should be greater than or equal to 1 [type=greater_than_equal, input_value='0', input_type=str]
>> Pub/Sub retries a non-2xx with backoff (10 s to 600 s, twelve attempts: eventarc.tf), then ingest-dlq: make dlq about an hour after this line
```

**`step_02_start_the_drill_then_watch_the_first_retri(session)` — Poison: a message that can never succeed, and the retries you can watch / Do it: start the drill, then watch the first retries**

The first block uploads the empty PDF and waits for the worker's first refusal; it prints the validation error the worker logged. Leave a few minutes, then the second block lists every POST the subscription made and every refusal the worker logged since. Note the gaps between the timestamps.

Operation: bash — run in the operator shell, a few minutes later (read-only).

Manual action: The poison retries are asynchronous. Wait a few minutes after the drill, then type done to read its retry records. This does not prove a dead letter has arrived.

IDE adaptation: Pause before this cell for the page's manual step, a browser action or a wait (the README's Manual action). Type done to continue, or stop and rerun later. The cell then runs as the page gives it, unless another adaptation here says otherwise.

### demo_06_the_batch_lane_the_page_ceiling_the_queued_claim_the_job.py

The queue is a Firestore query the kit prints for you. The job and its schedule exist because Module 0 declared them with make batch-job before it loaded the corpus; the box above read the job's name off the worker. The queue is a Firestore query the kit prints for you. The job and its schedule exist because Module 0 declared them with make batch-job before it loaded the corpus; the box above read the job's name off the worker. The job keeps its own log. Its ingest_ok lines are the documents it indexed, and on your lane those are Module 0's corpus load: the 236-, 116- and 86-page Acts in acme and the 116- and 86-page ones in zeta, each line with lane: batch where the worker's say push.

**`step_01_read_the_lane_rs_0(session)` — The batch lane: the page ceiling, the queued claim, the job / Read the lane, Rs 0**

The queue is a Firestore query the kit prints for you. The job and its schedule exist because Module 0 declared them with make batch-job before it loaded the corpus; the box above read the job's name off the worker.

Operation: bash — run in the operator shell, in $DEMO_ROOT (read-only).

Expected shape, not a promised result:

```text
0 queued document(s)
taskCount: 1
maxRetries: 0
timeoutSeconds: 7200s
image: asia-south1-docker.pkg.dev/documind-ai-YOUR-ID/documind/ingest:COMMIT
args: ['batch.py', '--project', 'documind-ai-YOUR-ID']
15 * * * *	Asia/Kolkata	ENABLED
```

**`step_02_read_the_lane_rs_0(session)` — The batch lane: the page ceiling, the queued claim, the job / Read the lane, Rs 0**

The queue is a Firestore query the kit prints for you. The job and its schedule exist because Module 0 declared them with make batch-job before it loaded the corpus; the box above read the job's name off the worker. The job keeps its own log. Its ingest_ok lines are the documents it indexed, and on your lane those are Module 0's corpus load: the 236-, 116- and 86-page Acts in acme and the 116- and 86-page ones in zeta, each line with lane: batch where the worker's say push.

Operation: bash — run in the operator shell (read-only; the job's lines of the last thirty days).

Expected shape, not a promised result:

```text
[awaiting the author's run: data/batch_ingest_ok.txt]
```

### optional/demo_06_the_batch_lane_the_page_ceiling_the_queued_claim_the_job.py

Optional, and it costs money (the page's own box): join the CGST and IT Acts into a 270-page PDF and upload it to acme. The worker queues it for the batch lane. Where the batch job is declared, as Module 0 declares it, it parses all 270 pages at once: about Rs 34 on the OCR processor or Rs 230 on the Layout Parser, plus embeddings. The second function waits for the job, withdraws the bundle and deletes every generation of its object, so no duplicate of the two Acts stays in acme. Decide before you run it.

**`step_01_read_the_lane_rs_0(session)` — The batch lane: the page ceiling, the queued claim, the job / Read the lane, Rs 0**

The job keeps its own log. Its ingest_ok lines are the documents it indexed, and on your lane those are Module 0's corpus load: the 236-, 116- and 86-page Acts in acme and the 116- and 86-page ones in zeta, each line with lane: batch where the worker's say push. Module 0's corpus load already sent five PDFs down this lane. To watch the hand-off as it happens, the drill makes one more: the CGST Act (236 pages) and the IT Act (34) joined with pypdf on your machine, at no cost. Uploading it costs nothing either, and that is the point of the first half: the worker counts 270 pages, writes the queued claim, answers 200, and no page has been sent to Document AI. The second half is where the money goes. With the job declared, as on your lane, the worker starts it at once and it parses all 270 pages: about Rs 34 on the OCR processor, about Rs 230 on the Layout Parser (at the list prices lesson 1.2 quoted and Rs 85 to the dollar), plus a few rupees of embeddings for roughly six hundred windows. On a lane without the job, the claim simply waits, and make queued shows it. Either way the bundle is a second copy of two Acts acme already holds, so the drill ends by taking it out again, with the block after it. Decide before you upload.

Operation: bash — run in the operator shell, in $DEMO_ROOT (the join is free; the upload starts the paid parse if the job is declared).

Expected shape, not a promised result:

```text
bundle pages: 270
>> queued: pages, consumer: 270	documind-ingest-batch started (run requested); the hourly schedule backstops it
1 queued document(s)
  acme_3ff3f2ac3237...  gs://documind-ai-YOUR-ID-uploads/acme/cgst_it_bundle.pdf  pages=270  generation=1758543112345678
```

**`step_02_read_the_lane_rs_0(session)` — The batch lane: the page ceiling, the queued claim, the job / Read the lane, Rs 0**

With the job declared, the queue empties within minutes and the worker's usual records appear for the bundle, this time with lane: batch on the ingest_ok line and a batch_run line from the job. Without it, the claim stays queued; make batch-job declares and schedules the job with a plan through make plan's guard, then its apply (keep BATCH_JOB=true on every later make plan or make up, or the guard refuses the plan that would delete the job), and make batch starts a run and waits for it. Then take the bundle out. Left in place, it answers acme's questions as a second copy of the CGST and IT Acts beside the real ones, and on a lane without the job its queued claim waits for the first batch run to index it. The block waits while the job is still busy with the bundle, then withdraws what the job indexed with make retire (lesson 1.7's target: the rows retired, the datapoints and the managed copies out, the ledger row withdrawn) and deletes every generation of the object, so no later event or batch run can read those bytes again. A queued claim on a lane without the job is recorded as gone by the first run that reaches it.

Operation: bash — run in the operator shell, in $DEMO_ROOT, only if you uploaded the bundle (waits for the job, withdraws the bundle, deletes its object).

Expected shape, not a promised result:

```text
the bundle's claim: {'acme_3ff3f2ac3237...': 'indexed'}
{"event": "reconcile_withdrawn", "gcs_uri": "gs://documind-ai-YOUR-ID-uploads/acme/cgst_it_bundle.pdf", "fingerprint": "...", "retired_doc_keys": ["acme_3ff3f2ac3237..."], "retired_ids": ["acme:3ff3f2ac3237...#0", ...], "retired_chunks": N, "datapoints_removed": N, "note": "a tombstone: the object is kept and nothing automatic re-ingests it; make restore SOURCE= does"}
Removing gs://documind-ai-YOUR-ID-uploads/acme/cgst_it_bundle.pdf#GENERATION...
0 queued document(s)
```

### demo_07_dead_letters_reading_the_queue_deciding_cleaning_up.py

The poison message from step 5 reaches the queue about an hour after its first refusal. Run the first line then; an empty listing earlier is the retries still running, not a fault. The second read decodes the message's own record, the same JSON the worker refused, to see the size of zero with your own eyes.

**`step_01_when_it_has_landed(session)` — Dead letters: reading the queue, deciding, cleaning up / Read it, when it has landed**

The poison message from step 5 reaches the queue about an hour after its first refusal. Run the first line then; an empty listing earlier is the retries still running, not a fault. The second read decodes the message's own record, the same JSON the worker refused, to see the size of zero with your own eyes.

Operation: bash — run in the operator shell, about an hour after step 5 (both peek; nothing is acknowledged).

Manual action: Dead-letter delivery can take about an hour. Inspect the drill's dead letter only once it has landed. Stop here and rerun this demo later; the steps already completed will not run again.

IDE adaptation: Use a unique saved empty-object name and generation; inspect/acknowledge only its exact dead letter and delete only its owned object. Time-window retry logs alone cannot identify that object. Pause before this cell for the page's manual step, a browser action or a wait (the README's Manual action). Type done to continue, or stop and rerun later. The cell then runs as the page gives it, unless another adaptation here says otherwise.

Expected shape, not a promised result:

```text
MESSAGE_ID         OBJECT_ID                    EVENT_TIME                DELIVERY_ATTEMPT
12345678901234567  acme/poison-1758542871.pdf   2026-09-22T12:17:52.318Z  1
{'name': 'acme/poison-1758542871.pdf', 'size': '0', 'contentType': 'application/pdf', 'generation': '1758542872123456', 'timeCreated': '2026-09-22T12:17:52.101Z'}
```

### cleanup/demo_07_dead_letters_reading_the_queue_deciding_cleaning_up.py

At lesson end: This dead letter deserves the second choice: the object was never meant to be indexed. Acknowledge the message to remove it from the queue, and delete the empty object from the bucket, because an object with no ledger row is exactly what the nightly walk of lesson 1.8 looks for, and it would rewrite the object onto itself and send the same poison round again every night. Both commands change your lane; both act only on the drill's own artefacts.

**`step_01_decide_then_clean_up(session)` — Dead letters: reading the queue, deciding, cleaning up / Decide, then clean up**

This dead letter deserves the second choice: the object was never meant to be indexed. Acknowledge the message to remove it from the queue, and delete the empty object from the bucket, because an object with no ledger row is exactly what the nightly walk of lesson 1.8 looks for, and it would rewrite the object onto itself and send the same poison round again every night. Both commands change your lane; both act only on the drill's own artefacts.

Operation: bash — run in the operator shell (removes the drill's dead letter and the empty object; nothing else).

IDE adaptation: Use a unique saved empty-object name and generation; inspect/acknowledge only its exact dead letter and delete only its owned object. Time-window retry logs alone cannot identify that object.

Expected shape, not a promised result:

```text
Acked the messages with the following ackIds: [...]
Removing gs://documind-ai-YOUR-ID-uploads/acme/poison-1758542871.pdf...
```

### cleanup/demo_09_verify_it_yourself_the_checklist.py

At lesson end: Step 7 deletes the drill's empty object once its dead letter has landed, about an hour after step 5. If you leave before then, delete it now. The worker refuses the message at the contract and never reads the object, so the retries run to the twelfth and the dead letter lands just the same; but an object with no ledger row is exactly what lesson 1.8's walk plans to rewrite onto itself, and that lesson's clean baseline would refuse to start with it there. The block deletes every drill object still in acme, and nothing else, then lists the batch queue, which should be empty.

**`step_01_before_you_leave_the_drill_s_empty_object(session)` — Verify it yourself: the checklist / Before you leave: the drill's empty object, whatever step 7 did**

Step 7 deletes the drill's empty object once its dead letter has landed, about an hour after step 5. If you leave before then, delete it now. The worker refuses the message at the contract and never reads the object, so the retries run to the twelfth and the dead letter lands just the same; but an object with no ledger row is exactly what lesson 1.8's walk plans to rewrite onto itself, and that lesson's clean baseline would refuse to start with it there. The block deletes every drill object still in acme, and nothing else, then lists the batch queue, which should be empty.

Operation: bash — run in the operator shell, in $DEMO_ROOT, before you leave this lesson (deletes only the drill's empty objects).

Expected shape, not a promised result:

```text
Removing gs://documind-ai-YOUR-ID-uploads/acme/poison-1758542871.pdf...
0 queued document(s)
```

### setup/restore_settings.py

At lesson end: DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. make up pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like acme:acme_497809ff...#rag-532341da71fe, a page of null even for a PDF, and stages.retrieval_backend: rag_engine. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors. The pin back is a separate window on purpose: pasted together with the line above, it would put acme straight back on RAG Engine before the lesson began. Leave it until the lesson's last step is done.

**`step_01_which_store_answers_acme_pin_it_to_the_kit(session)` — Before you run anything: set up the shell / Which store answers acme? Pin it to the kit's own index for this lesson**

DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. make up pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like acme:acme_497809ff...#rag-532341da71fe, a page of null even for a PDF, and stages.retrieval_backend: rag_engine. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors. The pin back is a separate window on purpose: pasted together with the line above, it would put acme straight back on RAG Engine before the lesson began. Leave it until the lesson's last step is done.

Operation: bash — run in the operator shell when you finish the lesson, not now.

IDE adaptation: Run at lesson end despite its early HTML position, as the source label explicitly instructs.

### setup/finish.py

Run the listed cleanup sections in order, even after a failure; retain evidence and restore saved settings.

## Source and coverage

[Reading guide](GUIDE.md) retains explanatory prose and UI instructions from the lesson's main page, `Netsetos_GCP_Capstone_1.5_Upload_Events_WIX.html`. All 49 original windows are accounted for in `lesson_map.json`: executable steps, shared setup, or read-only examples. Reviewed source: `4fbec91763995b8d073367aaca88bc14e2aea2b3`.

Source line numbers refer to the teaching HTML before generated IDE-link blocks. Use the numbered section anchor/heading to find the example in the rendered page; its link opens this same learner file.
