# Lesson 10.12 run list: the recorded runs, and the live outputs the page still needs

The page builds from the kit and from `lessons/10-agent-patterns/10.12-case-room/data/`. It needs the chat image's pins
(LangGraph 1.2.12), because the build runs the Case Room offline for its desk and its cells:

    <the chat venv's python> pagekit/build.py 10.12 && python pagekit/check_lesson.py 10.12 && python pagekit/audit_pages.py 10.12

On the authoring machine the chat venv is `D:\netsetos\cohort-2\code\agentic_workshop\venvs312\chat\Scripts\python.exe`
(Python 3.12.10); on Linux, any venv with `deploy/services/chat/requirements.txt` installed. A build takes a minute or
two. Node must be on the PATH: it runs the desk's script on every panel.

There are two kinds of file in `data/`.

- **Three offline recordings** (`case_eval_baseline.txt`, `case_attacks.txt`, `case_examiner.txt`): the kit's own output
  at Rs 0, recorded once and shown as it was printed. The build holds each against the kit and stops when the kit no
  longer prints it: run the command again, copy its output in, rebuild. They need no lane.
- **Two live recordings** (`case_eval_live_baseline.txt`, `case_eval_live_dismissal.txt`): the author's lane. Until they
  are recorded the page shows `[awaiting the author's run: data/NAME]`, and `check_lesson.py` notes the count.

## The offline recordings (Rs 0, no lane, no credential)

Recorded on 26 October 2026 on the authoring Windows machine, from `deploy/` on branch `claude/m10-page`; all three
again the same day on `claude/module-10-complete` once the case set had grown to 60 (only the Examiner's changed); and
the attack table once more when the reckoner's stall rule added its two rows. `case_eval_baseline.txt` again on 10
December 2026, once the reckoner's prompt named each line's calculator (commit `b0f675c`) and the script's count rose
to Rs 3.3911; on Python 3.13.7 with the chat image's pins, the authoring machine's 3.12 being gone, which changes no
count: the script counts the text of each message. The lane was deleted on 26 October, and the
make targets need bash and a learner checkout, so each recording is the script its make target runs, run with the
interpreter that target would use. Each script is the whole recipe: `commands/agent-turn.sh` and
`commands/case-examiner.sh` only make their venv, `pip install -q` the pins (which prints nothing) and `exec` the script
with its arguments. What was recorded is everything the script printed, stdout and stderr together, in the order it
printed them, with nothing trimmed.

The command a learner runs, in the operator shell in `$DEMO_ROOT`, and what was run to record it:

| Data file | The learner's command | Recorded with | What it shows |
|---|---|---|---|
| `case_eval_baseline.txt` | `make case-eval OFFLINE=1 CASE=ff-acme-e3-baseline` | `python commands/case_room.py --offline --case ff-acme-e3-baseline`, in the chat venv | step 3: the case's run on S, its sixteen events, lines, clocks, statement and hand-over |
| `case_attacks.txt` | `make case-attacks OFFLINE=1` | `python evals/case_attacks.py --offline`, in the chat venv | step 10: one progress line a run (stderr), then the attack table (stdout) |
| `case_examiner.txt` | `make case-examiner OFFLINE=1` | `python commands/case_examiner.py --offline`, in a venv with the chat image's pins and the A2A peer's (`-r services/chat/requirements.txt -r services/agent/requirements.txt`, Python 3.12.10), as `commands/case-examiner.sh` makes `~/case-a2a-venv` | step 12: the Examiner's runs over A2A, its report and its probes |

One substitution, in `case_examiner.txt` only: its last line names the bundle by its absolute path, which on the
recording machine was the Windows worktree's `deploy\evals\reports\case-examiner.jsonl`. It is written as the learner's
checkout prints it, `/home/you/deploy_module_rag/evals/reports/case-examiner.jsonl`. Nothing else was changed. The run
also leaves that bundle in `evals/reports/`, which git ignores.

**How the build holds them:**

- `case_eval_baseline.txt` must equal `case_room.summary()` of the build's own run of the case, character for character.
- `case_attacks.txt` must equal a fresh run of `evals/case_attacks.py --offline` (its stderr, then its stdout), and the
  page's sentences about four rows are checked against its table.
- `case_examiner.txt` cannot be run again by the build: the Examiner's face is an A2A server, which needs a2a-sdk's
  http-server extra and the A2A peer's pins, and the chat image's pins leave both out (`commands/case-examiner.sh`). So
  it is checked against the case set: its header names every case of acme and zeta, each run line names the case and
  the outcome the case set gives it, in the set's order, every case is verified, and every probe held.

**After the case set changes** (cases added, as when it grew to 60, or an outcome changed): the Examiner's
recording goes stale and the build stops, saying so. Record all three again (the baseline's and the attack table may not
have changed; the build says which), then rebuild:

```bash
cd ~/deploy_module_rag     # or deploy/ in this repository
make case-eval OFFLINE=1 CASE=ff-acme-e3-baseline > ~/case_eval_baseline.txt 2>&1
make case-attacks OFFLINE=1 > ~/case_attacks.txt 2>&1
make case-examiner OFFLINE=1 > ~/case_examiner.txt 2>&1
```

Copy the three files into `data/`. On a learner checkout the paths are already the learner's; on this repository, replace
the absolute path of `deploy/` on the Examiner's last line with `/home/you/deploy_module_rag`, as above. Make, in WSL or
Linux, prints the same as the scripts, since each recipe only execs its script.

## Before the live runs

- **The lane:** a new one, since the lane these runs were planned on was deleted on 26 October 2026: up, in the shape
  lesson 0.3 deploys, with the corpus ingested (Module 1), and acme's and zeta's stored
  rows carrying their document classes: the scouts search by class, and the Desk's search drops a passage with no class.
  If lesson 10.1's setup line has not run on the lane, run it once (no model call; it writes the doc_type registries and
  relabels the rows):

      for t in acme zeta; do make doc-types PROJECT="$PROJECT" TENANT=$t SEED=manifest APPLY=1; done

  An exit status of 3 means BigQuery deferred a statement: run it again later, as its last line says.
- **Where:** the operator shell, in the kit (`~/deploy_module_rag`), after the page's shared setup block (lesson 1.1's),
  which exports `PROJECT` and `REGION`. Pass `REGION` on every line: `commands/agent-turn.sh` builds rag-api's address
  from it.
- **The venv:** the first `make case-eval` builds `~/graph-venv` with `services/chat/requirements.txt`. pip's own notices
  are not part of a recording.
- **What to record:** what the terminal shows, stdout and stderr together, with nothing trimmed.
- **Placeholders:** project id `documind-ai-YOUR-ID`, project number `NUMBER`, home directory `/home/you`, your email
  `you@your-company.com`. The case's run prints no project id or number; check anyway. `check_lesson.py` refuses a real
  project id, a project number in a URL or resource path, a personal mailbox and every string in `.publish-deny`.

## The live runs

| # | Data file | Page step | Time (an estimate) | Cost |
|---|---|---|---|---|
| 1 | `case_eval_live_baseline.txt` | 3, the same case on Gemini | a minute or two | 16 calls by the script's count: about Rs 2.74 before thinking, plus Rs 10.20 for each 1,000 thinking tokens a call, plus rag-api's searches; the treasurer holds it to Rs 40, give or take a slice's last call |
| 2 | `case_eval_live_dismissal.txt` | 3, a contested point on Gemini | a minute or two | 19 calls by the script's count, the Bench's samples among them: about Rs 2.76 before thinking, plus Rs 12.11 for each 1,000 thinking tokens a call, plus rag-api's searches; the treasurer holds it to Rs 40, give or take a slice's last call |

**In all:** about Rs 5.49 before thinking for the two, plus Rs 22.31 for each 1,000 thinking tokens a call, and Rs 80
at most, give or take each slice's last call.

How the costs are computed (`build.py` checks every figure above against its own runs, and step 11's cell prints the
first): the offline run of each case on S, every model call with the script's own counts (four characters a token for
what each call is sent and writes, 64 thinking tokens a call), priced at `gemini-3.6-flash`'s USD 1.50 in and 7.50 out
per million at Rs 85 to the dollar (`shared/prices.py`): Rs 3.3911 for the baseline's 16 calls, of which Rs 0.6528 is
the script's thinking. A live model's thinking is its own, billed as output, Rs 0.6375 for every 1,000 tokens a call. The
live prompts are the scripted ones' words (`commands/case_room.py` tells a real model what the scripted one is handed),
but Gemini counts its own tokens and may call a tool more or fewer times, and a live Bench takes two to five samples. The
treasurer's budget, Rs 40 and 80 calls a case, is the ceiling whatever the model does, give or take a slice's last call:
each slice is checked before a call, so the call that crosses its line in rupees or seconds is the last one billed.

The page's prose says what each recording should show, read from the kit's code. If a recording disagrees, the
recording is right: say so, and the prose changes with it.

### 1. `data/case_eval_live_baseline.txt` (step 3)

```bash
make case-eval PROJECT="$PROJECT" REGION="$REGION" CASE=ff-acme-e3-baseline 2>&1 | tee ~/case_eval_live_baseline.txt
```

Expect `ff-acme-e3-baseline on arm S: handed_over (achieved: signed by a second payroll person)`; a second line with
the model calls and `Rs ... (Gemini at list price, and Rs ... for rag-api's searches)`; the registrar's events, each
`ok` or `NO` with its reason; `lines: notice_end due, leave_encashed due, gratuity due, final_wages due, wages_due due,
gratuity_due due`; `clock wages_due: 2026-12-08` and `clock gratuity_due: 2027-01-03`; the statement, its figures as the
offline run's (45 days, Rs 2,40,000, Rs 6,710, 4 December 2026), since every figure is a calculator's; and `handed over
to payroll as <key>, signed by payroll2@acme.example`. A `NO` on a scout's quote or a calculation is the registrar at
work: the role is sent again, told why. If the run ends anywhere else (`stopped`, `unachievable`, `awaiting_sign_off`),
record it as it is and say so: the page's prose for this run changes.

### 2. `data/case_eval_live_dismissal.txt` (step 3)

```bash
make case-eval PROJECT="$PROJECT" REGION="$REGION" CASE=ff-acme-dismissal 2>&1 | tee ~/case_eval_live_dismissal.txt
```

Expect `ff-acme-dismissal on arm S: handed_over (...)`, an `ok auditor -> points gratuity_forfeiture` event, and a
`bench -> interpretations gratuity_forfeiture: <status>` event. Live, the case's scripted split plays no part: if every
Gemini sample chose `not_forfeited`, the status is `provisional` and no legal reviewer is asked; otherwise it is
`escalated`, and after `registrar -> handover payroll case <key>` comes `seat:legal_reviewer -> interpretations
gratuity_forfeiture: not_forfeited by grc1@acme.example`, the case's own answer. Either is a correct run: note which in
the pull request, since the page's sentence under the run names both. `clock wages_due: 2026-11-17`.

## After the run

Copy the two files into `data/`, rebuild with the chat venv, and check and audit as above. Each live recording must start
with its case's first line (the build checks), and then the page shows it in place of its stand-in. The page's digest
changes with any rebuild that changes the page: record it in `tools/workshop_demo_reviewed.json` and regenerate the demos
(`python tools/build_workshop_demos.py`, then `git add` and `python tools/kit_index.py`).
