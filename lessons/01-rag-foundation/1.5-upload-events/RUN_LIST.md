# Lesson 1.5 run list: the live outputs the page still needs

The page builds without them: each output below shows a marked stand-in, `[awaiting the author's run: data/NAME]`,
until its file exists in `lessons/01-rag-foundation/1.5-upload-events/data/`. Record each file once from your lane,
replace every identifier with the course's placeholders, then rebuild and check:

    python pagekit/build.py 1.5 && python pagekit/check_lesson.py 1.5 && python pagekit/audit_pages.py 1.5

## Before the run

- **The lane:** deployed by Module 0 with the batch lane on from the start: `make batch-job`, the worker deployed
  again (`BATCH_JOB` and `MAX_INLINE_PAGES=60` in its environment), then `make ingest-corpus` and `make batch` until
  `make queued` says `0 queued document(s)`.
- **Where:** the operator shell, in the kit (`~/deploy_module_rag`), after the page's shared setup block (lesson 1.1's).
- **Placeholders:** project id `documind-ai-YOUR-ID`; project number `NUMBER`. Times and chunk counts may stay.

## The runs

| # | Data file | Page step | Time | Cost |
|---|---|---|---|---|
| 1 | `data/batch_ingest_ok.txt` | 6, the batch job's own `ingest_ok` lines | seconds | none: one log read |

### 1. `data/batch_ingest_ok.txt` (step 6)

```bash
gcloud logging read "resource.type=\"cloud_run_job\" AND resource.labels.job_name=\"documind-ingest-batch\" AND jsonPayload.event=\"ingest_ok\"" \
  --project "$PROJECT" --freshness 30d --limit 10 --format='table(timestamp,jsonPayload.tenant,jsonPayload.lane,jsonPayload.pages,jsonPayload.chunks)'
```

Expect the table's header and five rows, newest first, each with `lane` `batch`: acme's 236-, 116- and 86-page Acts
(`cgst_act_2017.pdf`, `code_on_social_security_2020.pdf`, `osh_code_2020.pdf`) and zeta's 116- and 86-page ones, the
documents over the lane's 60-page ceiling. If the read prints nothing, the job's lines are not where the page says
they are: say so, and the page changes with the recording.
