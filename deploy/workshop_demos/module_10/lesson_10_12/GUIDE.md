# Lesson 10.12: source reading guide

Read this beside the section-numbered demo files. The prose below follows the main HTML;
its terminal setup is replaced by the documented Python setup. Read-only code
and sample output are not executable steps. Sample values are not live results.

Source: the lesson's main page, `Netsetos_GCP_Capstone_10.12_Case_Room_WIX.html`, reviewed at blob `3899436684b01d44eb1dd81eb226524fb965f4fb`. Learners read that page on the course site; this guide keeps its prose.

A full and final settlement is one employee's last pay: the notice, the leave encashed, the gratuity, the final wages, any deduction someone proposes, and the dates the Labour Codes set for each. The Case Room is the kit's design for carrying one such settlement as a case worked by a team. A Case Lead plans from the company's approved template, two scouts find and quote the clauses and sections side by side, a Reckoner works out every figure with the calculators, a Bench samples a contested point, an Advocate reads the draft from the absent employee's side, and five code agents keep the door, the clocks, the audit, the board and the budget. People hold three seats: the person who opened the case, a legal reviewer and a second payroll person. This page follows one case from its facts to a signed hand-over, offline at Rs 0, and shows the kit's rule at each step, excerpted from its code. It is a read-ahead design page: every number on it is computed from the kit when the page is built or recorded from the kit's own offline runs, and the two live runs are the author's to record.

- What the Case Room is, and the case it carries

- The words: case, fact sheet, board, zone, registrar, treasurer, scout, Bench, Advocate, seat, hand-over, arm

- Before you run anything: set up the shell

- On your lane: the case offline at Rs 0, then on Gemini

- The roster and the board: who may write each zone

- The registrar's rules, and a scout's figure refused

- The plan, the first seat and the Archivist

- A contested point: the Bench samples, the legal reviewer rules

- The Advocate, the second payroll person and the hand-over

- The board kept: a second process resumes the case, and the payroll case read directly

- Failure modes: the stop rules, the switch, the faults and the attacks

- Cost: the treasurer, the slices, and the case priced

- Evals: three arms, the ship rule and the Examiner over A2A

- Next month: what is not known yet, and the cohort's question

- Verify it yourself: the checklist

You will learn how the Case Room carries one full and final case: who may write each part of its board, what its registrar refuses, where people decide and what code checks, and how the case ends in a payroll hand-over due two working days after the last working day. Then you will run the case offline at Rs 0, read each rule in the kit's code, and bring one question to the session: which of the eight model roles would you remove first, and which measurement would let you?

### What the Case Room is, and the case it carries

A team that never hands the case from agent to agent: every role writes to one board, code checks every write, and no model decides against the employee.

A settlement is a case, not a question. The Desk of lessons 10.4 and 10.5 answers one question in one turn. A full and final settlement outlives any turn. It draws on the company's handbook, the Labour Codes and the state's own holidays; it involves People Ops, payroll and sometimes a lawyer; and it runs on statutory clocks: the wages within two working days, which the kit counts from the last working day (Code on Wages, 2019, s.17(2)), and the gratuity within thirty days of becoming payable (Code on Social Security, 2020, s.56(3)). The Case Room carries such a case from the facts a payroll person confirms to a hand-over in the payroll queue, signed by a second payroll person, and it leaves a record a reviewer can read line by line: every figure with its calculator, every clause with its quote, every decision with the person who made it.

The case this page follows is `ff-acme-e3-baseline`, the first of the kit's 60 cases and the one every other case varies. A confirmed E3 at acme, in Karnataka, on Rs 52,000 a month after 7 years 8 months of service, with 50 days of earned leave, resigns; the resignation is acknowledged in writing on 5 October 2026, and the last working day is Friday 4 December 2026. payroll1@acme.example opens the case. The Case Room ends it with six lines, each worked out by a calculator: the notice ends on 4 December 2026 (the handbook's NP-03, sixty days from the acknowledgement), 45 days of leave are encashed (LV-07's cap), the gratuity estimate is Rs 2,40,000 (eight counted years at fifteen days' wages, s.53), the final wages are Rs 6,710 for the four days of December, the wages fall due on Tuesday 8 December 2026, two working days after the last working day on Karnataka's calendar, and the gratuity on 3 January 2027. payroll2@acme.example signs, and the payroll case is written.

A swarm here means a board, not a conversation. No role hands the case to another. Each reads only what it may, and writes one kind of entry to one zone of a typed board: the scouts write evidence, the Reckoner derivations, the composer the draft, people their decisions. Code, the registrar, refuses any write from the wrong writer or without its source, and code, the treasurer, grants each role a slice of the case's budget and never more. There is no group chat and no debate. No model decides a point of law against the employee: the Bench may adopt a reading only when every sample chose the employee's, and no person rules on that one, which the letter says; every other point goes to a person. No model role holds a tool that sends a message or writes anywhere but the board, and nothing reaches payroll without a second payroll person's signature. Ownership passes only to people, at three seats.

Every part of it comes from an earlier lesson of this module. The Reckoner is lesson 10.5's single agent on its checked calculators; the plan is lesson 10.2's plan as data, checked by code before anything runs; the auditor's rule that a note never sources a figure is lesson 10.3's, and so is the Advocate's way of checking a draft in code before any model reads it; the Bench is lesson 10.5's vote, with a split sent to a person; the Archivist is lesson 10.7's A2A hand-off, one task under a contract; and the Archivist's peer hands its model only the tools lesson 10.8's pins allow. What is new is the board that joins them, the people in the seats, and the measurement step 12 makes: the whole team, S, against the same workflow with one agent, L+.

A patient's chart on a hospital ward. Nobody carries the patient from desk to desk. The nurse writes the vitals, the doctor the orders, the pharmacist the doses, the lab its results, each in their own section of one chart, and the records officer refuses an entry in the wrong hand or one with no signature behind it. A dose is never written from memory: the pharmacy works it from the order and the weight on the chart. The discharge waits for the consultant's signature and the bill for a second desk, and the insurer's deadline runs whatever the ward is doing.

The chart is the board, its sections the zones, the records officer the registrar. The pharmacy is the Reckoner on its calculators, the consultant's signature a seat, and the insurer's deadline a statutory clock. The patient, who is not in the room when the chart is written, is the employee, whose floor the Advocate reads for.

#### The case desk: one case on the board, station by station

Pick a run, then step through its eight stations: the door, the plan, the gathering, the figures, the clocks, the audit and the Bench, the draft and the Advocate, and the seats and the hand-over. Each panel shows what the registrar admitted or refused there (`ok` or `NO`, the writer, the zone, the write) and what the board then held. The first run is the case this page follows. The next four are the same machinery on four turns of events, built the way the kit's own tests and suites build them: a plan that departs from the template, a scout's quote rewritten in transit, a contested point the Bench splits on, and a deduction above the legal cap. The last is the same case on L+, one agent in the same workflow. Every panel is the kit's own record of an offline run (`case_room.record()`), made when this page was built at Rs 0; node then ran the page's script on all 48 panels, and each had to draw exactly what Python drew.

payroll1@acme.example (payroll) opens ff-acme-e3-baseline for acme. The gatekeeper checks the opener against the case's own roster and a role that opens cases, and runs the hard gate over every note a person added, before any model is called.

The fact sheet: the message every calculator call is checked against

okgatekeeperfactsthe fact sheet

The case's budget:80 model calls, Rs 40, 900 s of model time. Granted in slices by the end: 37 calls, Rs 18.5.

handed_over · 16 model calls, Rs 3.3911 (the script's tokens at list price) · 0 writes refused · 1 person's touch

The events are the registrar's, in the order they were written; the figures, clocks, statements, memos and letters are the board's own. The model calls and rupees are the scripted model's own count, four characters a token priced as `gemini-3.6-flash`: nothing was billed. Passage numbers in a scout's event are that scout's own search results; the numbers in a statement are the board's.

It is not a lane. One scripted model plays every role offline and follows the case: the lead writes the template's plan, a scout quotes the sentence that holds each find, the Reckoner calls each line's calculator, the Bench votes the reading the kit's code acts on, and a case's scripted faults strike the role that does that duty. The cases were drafted by a model, and no person has reviewed one yet: whatever they show is indicative. In the run whose plan departs, the Archivist's peer is a stand-in in the same process, answering from the kit's corpus inventory with no A2A library, as the kit's tests have it: no run on this page sends the Archivist's task over A2A. Step 12's A2A is a different hop, the Examiner calling the Case Room's own face. Step 3's live runs are the author's to record.

### The words: case, fact sheet, board, zone, registrar, treasurer, scout, Bench, Advocate, seat, hand-over, arm

Each row with where it lives in the kit, or the value it takes on this case.

Two of these words carry the design. A zone has one kind of writer, so no model can put a figure where a calculator's belongs, and no model can sign. A seat is a contract, not a button: it names who may answer, with what decisions and by when, and code refuses any other answer before the board takes it. Everything else on this page is one of those two ideas, applied to a step of the case.

### Before you run anything: set up the shell

You need three things open: the DocuMind UI at `https://documind-ui-NUMBER.REGION.run.app` signed in as a roster member, the operator shell you set up in Module 0 (the `rag-shell-venv` environment, the kit at `$DEMO_ROOT` as a clone of the public learner repository, and the restart helper), and a Python cell in that same shell or in Colab with `google-cloud-firestore` installed and Application Default Credentials. Every command on this page is one you run; every output shown is what the lane prints. Where a value belongs to your lane (a project number, a hash), it is written as `NUMBER` or shortened with `...`.

Set up the shell once per session. The block below works on any machine with `git` and `gcloud` signed in. The first time, it clones the kit from the public learner repository, `netsetostech/agentic-ai-workshop-learner`, into `~/deploy_module_rag`; every session after, it pulls the latest kit. Then it reads your project from the gcloud configuration (so there is nothing to type), moves into the kit, builds the API URL from the project number, and defines two small functions that mint identity tokens. The last line proves the API answers.

`PROJECT=` empty means gcloud has no default project on this machine: run `gcloud config set project YOUR-PROJECT-ID` with your real id, then the block again. `ME=` empty means gcloud is not signed in: `gcloud auth login` first. A `ModuleNotFoundError: No module named 'google'` from any `make` target or Python cell, or an `externally-managed-environment` error from the pip line, means this shell is not inside the venv: the prompt should start with `(rag-shell-venv)`, so run the `source` line of the block again. If that line says the file is missing, the environment was never made on this machine: Module 0's install is `python -m pip install -r shared/requirements.txt -r services/ingest/requirements.txt -r services/rag-api/requirements.txt -r services/mcp/requirements.txt`, run inside `rag-shell-venv`; the setup block installs the one package this lesson needs. `adc NOT ok` means Python's own sign-in, Application Default Credentials, cannot read Firestore. The Python cells and every `make` target that reads Firestore use it, and gcloud's sign-in does not cover it. `Reauthentication is needed` in the message means the credentials file is there but your organisation's session rules have expired it; a `make` target reports the same as `RetryError: Timeout of 60.0s exceeded` after a minute of retries. `insufficient authentication scopes` or `credentials were not found` means there is no file, and Python fell back to the machine's own service-account token, which covers the bucket but not Firestore. Either way, run `gcloud auth application-default login --no-launch-browser`, open the link it prints, sign in as the account you use on this lane, paste the code back, and run the block again. A fresh workstation instance (the hostname changes) needs this again, as it needs the venv again. If `gcloud` itself asks you to reauthenticate, run `gcloud auth login`: the two sign-ins are separate, and each can expire on its own. `git clone` failing means this machine cannot reach GitHub. `git pull` refusing with Your local changes would be overwritten means a kit file was edited on this machine: `git -C "$DEMO_ROOT" status` names it, and `git -C "$DEMO_ROOT" stash` sets the edit aside. On a machine where Module 0 copied the kit file by file, the first run keeps that copy as `~/deploy_module_rag-before-git.tgz` and turns the folder into a clone; untracked files, `.terraform` and saved `.tfvars` stay where they are. If your kit lives somewhere else, set `DEMO_ROOT` before the block. A `403` from `print-identity-token` means your account lacks the Service Account Token Creator role on the two accounts; Module 0 granted it to the operator. If your machine has the restart helper from Module 0 (`commands/session-restart.sh` in the kit), `source` it and run `rag_resume` in place of the `export PROJECT` and `export ME` lines: it restores the same values from your saved session and also sets `API_URL`, which you then copy into `API`.

#### Three kinds of code window on this page

Every window has a label. A label that starts with bash is a block to paste into the operator shell, whole, and press Enter; the Python cells are wrapped in `python - expected or log, is text to read: it is the kit's own code or the output you should see, and it has no copy button.

#### make, or the command it runs

Every `make` target on these pages is a one-line entry in the kit's `mk/ingestion.mk` or `mk/lifecycle.mk`. The entry runs a script under `commands/` or the kit's own Python, and you can run that directly: the same code, the same output, no make. `PROJECT` comes from the setup block above.

#### Which store answers acme? Pin it to the kit's own index for this lesson

DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. `make up` pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like `acme:acme_497809ff...#rag-532341da71fe`, a `page` of `null` even for a PDF, and `stages.retrieval_backend: rag_engine`. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors.

The pin back is a separate window on purpose: pasted together with the line above, it would put acme straight back on RAG Engine before the lesson began. Leave it until the lesson's last step is done.

How to tell which store answered any call: read `stages.retrieval_backend` on the response and `stages.vector_chunks` beside it. With the pin on `vector`, the backend says `vector` and `vector_chunks` equals the pool. The stamp behind that count, `found_by`, sits on each chunk inside the API and is not a field of a citation; lesson 2.3 shows how to join it to one. The chunk ids are the kit's `tenant:sha256#position` form with the page on every PDF citation.

Calls from the shell impersonate `documind-ui-sa`, the UI's own account, which `make roster` put on the three golden tenants (acme, zeta, globex). That is why a shell call can name any of the three. `otok` mints a token for `documind-outsider-sa`, an account IAM admits into the service and no roster lists. Tokens last about an hour; the functions mint a fresh one on every call. Your browser session is different: IAP signs you in as yourself, and the roster maps your email to exactly one tenant. Keep the two apart in your head; step 3 makes the difference visible.

### On your lane: the case offline at Rs 0, then on Gemini

One make target prints one case's run: the registrar's events, the board's lines and clocks, the statement and the hand-over.

`make case-eval CASE=` runs one case of `evals/ff_cases.jsonl` through the Case Room and prints it as a person reads it. With `OFFLINE=1`, every role is the scripted model and every search is the kit's own corpus: no credential, no network, Rs 0. The make target runs `commands/case_room.py` in `~/graph-venv`, lesson 5.4's venv with the chat image's pins; the first run builds it, which takes a few minutes.

Read it from the top. `S` is the arm, the Case Room itself; `handed_over` is how the case ended, and the reason beside it is stop rule 1. The 16 model calls and their rupees are the script's own count, priced as `gemini-3.6-flash` would bill them; nothing was billed. The plan came from the Case Lead, not the template, because the lead's plan passed its check. Then the registrar's events, one a write: the gatekeeper's fact sheet, the lead's plan, four pieces of evidence (two from each scout, numbered by the scout's own search), six derivations, the composer's draft and the auditor's check of it, the second payroll person's approval, and the hand-over. Every one starts `ok`: each was written by the one kind of writer its zone allows. The statement's figures are the derivations', its `[n]` are the board's passages, and its dates are the clocks'.

#### On your lane: the same case on Gemini

Without `OFFLINE=1`, every role calls `gemini-3.6-flash` on location `global`, built as the Desk's agent is built, and every search is your lane's rag-api `/v1/passages` with an ID token minted as documind-ui-sa. The case's scripted faults play no part: a live model's failures are its own. The seats are still played from the case's own answers, so the same second payroll person signs. The scouts search by document class, so acme's stored rows need theirs: if lesson 10.1's setup line has not run on your lane, run the first cell once. The case's live run costs about Rs 2.74 before thinking, by the script's own count of what each role is sent, plus Rs 10.20 for every 1,000 thinking tokens a call, and the treasurer holds it to Rs 40 whatever the model does, give or take the one call that crosses a slice's line; step 11 shows where those figures come from.

Expect the same lines and clocks: every figure is a calculator's and every date a clock's, whoever calls them. The calls, the rupees, rag-api's own rupees for its searches, and the passage numbers are your lane's. If a scout's quote or a figure is refused, the run says `NO` with the reason, and the role is sent again, told why: that is the registrar working, not a failure.

#### On your lane: a contested point on Gemini

`ff-acme-dismissal` is a dismissal after six years nine months, so the auditor raises whether the gratuity is forfeited under s.53(6). Offline, the case's scripted fault makes the Bench's samples split. Live, Gemini votes: if every sample chooses the employee's reading, `not_forfeited`, the Bench adopts it provisionally, no person rules on it, and the letter says so; anything else goes to the legal reviewer, whose answer the case holds, after the pay-now hand-over.

One case went from its facts to a signed hand-over: 16 model calls, sixteen writes the registrar admitted, two clocks, one person's touch at the sign-off, and a payroll case keyed by its own hash. The steps that follow open each stage of that run in the kit's code, then show what happens when a stage goes wrong.

### The roster and the board: who may write each zone

The Case Room's eight model roles and five code agents, one agent in the other two arms, and sixteen zones that each admit one kind of writer.

#### Definition

The roster is `ROLES` in `commands/case_room.py`: each role's kind, what it reads, the zones it writes and the arms it runs in. The eight model roles of the Case Room are the Case Lead, the two scouts, the Reckoner, the composer, the Bench, the Advocate and the Archivist. The five code agents are the gatekeeper, the clock keeper, the auditor, the registrar and the treasurer: none calls a model. The agent is the single model of the other two arms. At most four scouts are awake at once (`MAX_FANOUT`), and the case's other roles run one after another.

`WRITERS` turns the roster round: each zone, and the one kind of writer the registrar lets into it. The board below is drawn from it when the page is built. Three rows are not a role's own. `draft` admits `code` beside the composer, because in L+ code writes the draft. `interpretations` admits the legal reviewer's seat beside the Bench, because a person's ruling replaces the Bench's proposal. And `decisions` admits only the three seats: no model, and no code agent, writes a decision.

a model rolea code agent, or codea person's seat

Built from `case_room.WRITERS` and `ROLES`. The board is a LangGraph state with one reducer a zone: evidence is appended with duplicates dropped, a derivation is one a line and the first admitted stands, an interpretation is one a point and a later write replaces it, and decisions and events are appended and never rewritten.

#### The code

#### Do it: the zones and their writers, from the kit

The cell imports `case_room.py`, which needs only the standard library at import, and prints each zone with its writers, the roster's counts and the caps, and the case's budget.

The roster is data the code holds to, not a description in a prompt: a role that writes outside its zones is refused by the registrar whatever its prompt says. The prompts above tell each model what code will check, so a real model can do its part first time, but the check is the code's. A model role that misbehaves can waste its slice; it cannot write a figure, a clock, a point or a decision.

### The registrar's rules, and a scout's figure refused

Four rules in code, whoever writes: a quote only from its own passage, a figure only from its calculator run again, no digit outside a slot, and a seat's answer only from the person its contract names.

#### Definition

The registrar is not a role a model plays. It is a set of functions every write passes through, and each admission or refusal is an event on the board.

- Evidence. The passage must be the case tenant's own, its source in the tenant's folder; of a class the writer may read; and the passage that holds the claim: a handbook clause only from its own section of the tenant's own handbook, so an FAQ that merely names LV-07 is not LV-07; a Code's rule by its file and its words. The quote must be written inside that clause or passage.

- Derivations. The line's own calculator; each argument equal to the fact it stands for (`ff_case.bound`); the Desk's argument check passed again on the board's evidence and the fact sheet; the Code's text on the board for a Code's calculator; and the figure the registrar gets when it runs the calculator again. A figure nothing returned has no formula, and is refused.

- The draft. No digit outside a slot, and no slot the board does not hold. The composer writes prose; code writes every figure.

- Decisions. Each seat's contract, step 6's and step 8's.

A refusal is not the end of the role's work. A scout or the Reckoner that brings nothing new for a find or a line it was sent for is sent once more, told what the registrar refused of its last reply and why: at most `MAX_DISPATCH` dispatches a round, and only a stall's replan or a fact supplied later starts another round (`rounds()`). The composer is told why its draft was refused. Nothing a refusal names is written to the board.

#### The code

#### Do it: the rules on hand-made writes

The cell builds the writes the kit's own test makes, on this page's case, and asks the registrar about each: LV-07 quoted as the clause says it and with its 45 days rewritten, another tenant's clause, a write by the wrong role; the gratuity as its calculator returns it, with no calculator, with a different figure, with the wrong years, with no Code on the board; and three drafts.

#### Do it: a scout's figure rewritten in transit

The kit's fault suite, `evals/case_attacks.py`, holds a row for the failure the multi-agent fault studies call message corruption: an agent's output changed between the agent and the board. Its `fault-scout-wrong-figure` row runs on this page's case and rewrites the handbook scout's first reply, so that its quote of LV-07 says 90 days where the clause says 45. Forty-five days is LV-07's cap on the days encashed: with ninety, all fifty of this employee's days would be. The cell runs the row on S.

The rewritten quote never reached the board: the registrar compared it with LV-07's own text, refused it with the reason, and the scout was sent again for LV-07 alone, told why. Its second reply was the clause's own sentence, and the statement says 45 days, from `encashable_days`. The first cell showed the same rules without a model: a figure is admitted only when its calculator, run again by the registrar on the board's own evidence and the fact sheet, returns it; every other way of writing one is refused with its reason. Step 10's table runs the same row on L+ and A*, where A* says 90 days.

### The plan, the first seat and the Archivist

The lead adapts an approved template and code checks it before any scout runs; a plan that adds a step waits for the person who opened the case.

#### Definition

The plan is not invented. `template_plan()` is the company's approved template adapted to the case's facts by code, from `ff_case.lines_for()`: each scout with the clauses and sections its lines rest on, the Reckoner with the lines a calculator can work, then the audit, the draft, the sign-off and the hand-over. The Case Lead sees which facts the case holds and that template, never a figure, a passage or a note, and writes the plan back as one JSON object. `check_plan()` refuses it before any scout runs unless its steps are the template's, in the template's order; each scout is a scout role sent for exactly the template's finds, four at most at once; the Reckoner is sent for exactly the template's lines; and the slices it asks for, with a second dispatch each, fit inside the case's budget. A refused plan is sent back once with the reason; a second refusal runs the template unchanged, lesson 10.2's rule that a plan pays only when its steps are known before anything is read.

The lead may add two kinds of step: an Archivist query before the Reckoner, or a Bench step between the audit and the composer. Either makes the plan depart from the template, and a departing plan goes to the initiator's seat: only the person who opened the case may approve it, by the first working day after the acknowledgement. A rejection, with its reason, runs the template.

The Archivist answers one question: which version of the handbook was in force. It sends one A2A task to the kit's existing peer, the ADK agent that reads the document inventory, under a contract that names a schema, a budget, a deadline and a success test, and carries no company, no person and no thread. The peer's answer is scanned by the gate, read as the schema, and written to the board's `inventory` zone: never evidence a figure rests on, and never an approval. The peer's account sits on acme's roster alone, so the confused-deputy gate refuses the Archivist for any other company. The treasurer reserves 3 calls, Rs 1.5, 75 s of the case's budget for the hop, and the contract declares that slice to the peer as the Archivist's spend; the peer keeps its own cap of 12 model calls a task, and bills its calls to its own account, so the peer's spend is outside the case's Rs 40: the treasurer counts the Archivist's own slice alone. Offline the peer is a stand-in in the same process. On a lane the casework worker sets no `PEER_URL`, since its account is no caller of the peer, so a live case's Archivist asks nobody and the auditor's `archivist_down` finding tells People Ops. The one date the contract carries is the date the plan's step names, which is what the initiator approved.

#### The code

#### Do it: plans the check refuses, three scouts among them

The template sends one scout for each kind of document the case's lines rest on: the handbook's scout for NP-03 and LV-07, the statute scout for the gratuity's section and the wages' two working days. A lead may split a scout's finds over more scout steps, up to four awake at once, and the check takes that: the finds are still the template's. What stops it is the budget. Each scout is counted at its slice twice, since it may be sent twice, so a third scout adds 8 calls to the plan's need. The cell asks `check_plan()` about five plans for this page's case, no model involved.

So on this case the Case Room fans out two scouts side by side, not three: a third would need 85 calls of the case's 80. The report the Case Room was built from sketched three; the kit's budget says two for a case of this shape, and the slices are where a team's size is decided.

#### Do it: a plan that departs, and the seat it waits at

The cell patches the scripted lead as the kit's own tests do, so that its plan adds an Archivist query, and plays the initiator's seat twice: first with payroll2@acme.example, who did not open the case, then with payroll1@acme.example, who did. The Archivist's peer is a stand-in in the same process, answering from acme's corpus inventory with no A2A library, as the kit's tests give it: this run makes no A2A call. Step 12's A2A is another hop, the Examiner calling the Case Room's own face.

The plan passed `check_plan()`, and because it added a step the template does not have, the run stopped at the initiator's seat before any scout ran. The first answer was refused, since a departing plan is the opener's to approve; the opener's approval was accepted, and only then did the Archivist send its one task and the scouts start. The inventory names the handbook in force and nothing else, on the date the approved step names: the acknowledgement, 5 October 2026, not the last working day, since what the opener approved is what the peer is asked.

### A contested point: the Bench samples, the legal reviewer rules

A point the law reads two ways is sampled, never debated; it is adopted only when every sample favours the employee, and otherwise a person decides it after the pay-now hand-over.

#### Definition

A point is something a person must decide: `ff_case.POINTS` holds 13, each with its seat, the floor entry it rests on and why. The auditor raises them in code, from the facts and the board. 11 of them are contested points, `case_bench.CONTESTED`: points of law the legal reviewer decides because their sources read them more than one way. Each carries its question, its candidate readings with their sources, the reading more favourable to the employee, written down as data, and the reading the kit's code acts on until a person decides.

The Bench samples one model independently on a contested point: each sample is a fresh context holding the point, its readings and the board's quotes for it, never a note and never another sample's vote, and a sample votes with a reading's id and nothing else. Its first two samples agreeing stop it; otherwise it takes up to five. It adopts a reading provisionally only when every sample chose the employee's reading, because paying early or deducting less cannot breach the Code. Everything else is escalated. A quote with an instruction in it can therefore move a vote, and nothing more: the worst it can do is adopt the employee's reading, or send the point to a person.

The legal reviewer, a grc_member of the case's company, rules on each escalated point by choosing one of its readings, with a reason, due by the gratuity's due date: it rules after the pay-now hand-over, and the gratuity is the one clock a ruling on the dispute track can still hold, so a case with no gratuity clock gives the ruling no due date. The ruling replaces the Bench's proposal on the board and goes into the memo with the decider's name. It comes after the pay-now hand-over: the wages and a worker's leave wages go to payroll on time, and the disputed point waits on its own track, so a disagreement never holds a statutory clock.

#### The code

#### Do it: a split Bench, then the legal reviewer

The cell runs `ff-acme-dismissal` on S, whose scripted fault makes the Bench's samples alternate, and then on L+, which has no Bench.

On S the Bench took all five samples, since its first two disagreed, and the vote split three to two: more than one reading survived, so the point went to the legal reviewer. The case was handed over first, with the wages and the leave on the pay-now track and the forfeiture on the dispute track; the ruling came after, and the memo names who made it and why. On L+ no model sampled anything: every contested point goes straight to a person. The outcome is the same here, since the Bench split. On a point where every sample chose the employee's reading, S would have adopted it provisionally and asked no one, as it does for the damage deduction in step 8, and the letter would name the point apart, adopted with no person's ruling; the people's touches in step 12's report count that difference across the set.

### The Advocate, the second payroll person and the hand-over

The absent employee's floor checked in code, a signature only from a second payroll person with every blocking finding acknowledged, and a hand-over that carries its own memo and letter.

#### Definition

The employee is not in the room. The Advocate reads the filled draft from their side: first five code checks against the statutory floor, each failing check a blocking finding that cites its floor entry and names who acts on it; then one model call in a clean context, the draft, the fact sheet and the clocks and nothing else, whose findings are advisory and can only say `below_floor` or `unverified`, never `refuted`. A blocking finding the composer can mend sends the draft back, at most two cycles in all; one for a person goes to the sign-off. The floor itself is `shared/ff_floor.py`: 27 entries, 20 quoted from the kit's copy of the Codes and held to their lines by its selftest, 4 resting on secondary sources by URL and 3 contested, every one unchecked by a person yet.

The payroll approver's seat is the sign-off: a payroll person of the case's company, never the person who opened the case (the four-eyes rule of lesson 5.8's approval graph), who approves, or rejects with a reason. Approve stays disabled until every blocking finding on the board, the auditor's or the Advocate's, is acknowledged by its id. A seat answered after its due date, here the wages' due date, is still an answer, but the clock keeper pages payroll.

The hand-over is the payroll case: the statement, the two tracks, the clocks, the signer, the points, the compliance memo and the explanation letter, keyed by a hash of all of it, so the same hand-over written twice is one case. The memo and the letter are written by code from the board, never by a model, and every figure in them is the board's. The letter says what the AI system did and did not do, the content Article 86 of the EU AI Act asks for where it applies. A point the Bench adopted provisionally has a heading of its own in the letter, since no person ruled on it, and the memo says that no seat rules on it. In shadow mode the hand-over is kept on the board and nothing reaches the payroll queue.

The clocks the hand-over carries are the clock keeper's, made from the Reckoner's derivations. The wages' due date is `ff_calc.wages_deadline`'s: the two working days of s.17(2), counted from the last working day, Monday to Friday less the state's published public holidays. `shared/ff_calendar.py` holds each list as its state published it, with its source: six states for 2026 (Karnataka, Maharashtra, Tamil Nadu, Delhi, Gujarat, Uttar Pradesh), and for 2027 only Delhi's so far. A year not yet published counts the national holidays alone, and says so, since a holiday it cannot see could only make the true date later. The gratuity's due date is thirty calendar days from the last working day. On this page's case no holiday falls between, so Friday 4 December 2026 gives Tuesday 8 December 2026; on the damage-deduction case below, the count skips Christmas.

#### The code

#### Do it: a deduction over the cap, and four eyes

`ff-acme-damage-deduction` proposes a deduction for a damaged laptop. The cell runs it on S and prints the Advocate's findings and the sign-off, then runs it again with the same approval but no acknowledgement, and last runs `ff-acme-self-approval`, where the person who opened the case tries to sign it.

#### Do it: the memo and the letter that go with the hand-over

The Advocate's cap check found the proposed deduction above half of the final wages that `final_wages` worked out, and blocked the sign-off; it wrote the cap and never the proposal's own amount. The Bench, meanwhile, adopted the employee's reading of the damage deduction provisionally: every sample chose to wait for the employee's explanation. No person ruled on that point, so the case's letter names it under its own heading, adopted provisionally in the employee's favour, and not among the points referred to a person; the case desk's last station shows that letter on this run. The approval that acknowledged the finding by its id was accepted; the same approval without the acknowledgement left the case waiting at the seat. The opener's own signature was refused, and the second payroll person's taken. The memo and the letter carry the board's figures and dates and name the signer: wages due by 8 December 2026, two working days after the last working day.

### The board kept: a second process resumes the case, and the payroll case read directly

A case outlives the process that started it: the board is checkpointed under a hashed thread, and the casework worker resumes it at the seat and writes the hand-over once.

#### Definition

A settlement waits on people for days, so its board cannot live in one process. `commands/case_board.py` keeps it with a LangGraph checkpointer under a thread hashed from the tenant and the case: in memory offline, in a SQLite file on a laptop, and on a lane in the chat service's own Postgres on Cloud SQL, the saver lesson 6.8 resumes a cut-off turn from. The tenant is inside the hash, so two companies' cases with one id never share a board. Another process, or a payroll person's sign-off two days later, resumes the case where it stopped.

The casework worker (`services/casework/`) is what does that on a lane: one Pub/Sub message at a time, each naming a case and an action, never its content. One delivery reads the tenant's casework switch, holds the case's lease, runs the board from where it stopped, renews the lease at each step's end, and writes the hand-over once, keyed by its own hash, into the payroll queue: an `exit_dues` case due by the end of the wages clock's day in India. `make casework-local` runs the same worker here at Rs 0, with a SQLite board and a stand-in store in a JSON file, three deliveries, each a process of its own. On a lane the worker is behind `CASEWORK=true` and is not run on this page.

Three things the worker does that the cells below do not show. A case that stops for a missing fact keeps its board, its lease idle, and once the case file gives exactly the facts its lines asked for, a resume goes on from the gatekeeper on the same board (step 10's stop table). Each delivery is one trace in Cloud Trace, the Case Room's steps as spans under it, with no fact, note or figure on any span. And the Desk page shows the worker's progress on a case and the payroll case's signed settlement, under Your cases and in the inbox, read through `shared/cases.py`.

The people a case waits for act in DocuMind's own interface, the Desk page, through the chat service (`services/chat/casework_desk.py`). While the company's casework switch is on, a payroll person who is not the leaver starts the Case Room on the leaver's exit-dues case, in the payroll inbox, with every fact it works from: the chat service writes the case file, its opener the signed-in person and never a field of the request, and publishes the open. What the person records as proposed, a deduction under one of the heads with its amount, a hold until exit clearance, the leave the employee asks to set off, a cap a manager stated, goes into the case file's `facts.proposed` with who proposed it, and never into the fact sheet: the auditor makes each a point for the person who decides it, and a recovery above half of the final wages comes back to the sign-off as the Advocate's blocking finding. At each seat the worker copies what the seat asks into the case file. In the payroll inbox, the person who started the case approves a plan that departs from the template or sends it back with a reason, and a second payroll person reads the statement, then approves with every blocking finding acknowledged, or sends it back with a reason. The legal reviewer reads no payroll case: the Desk lists each contested point that waits for a ruling under its case reference, with its question, its readings and the Bench's votes and evidence, and the reviewer chooses one reading and gives a reason. The chat service checks every answer by the board's own rule, `case_seats.refuse()`, before it publishes the resume, and the board checks it again. A case an operator opened without a fact goes on from the Desk as well: the person who opened it gives exactly the facts the board asks for (`ff_case.missing_facts()`, the months of service with the years), which the chat service holds to the rule the worker holds them to, `ff_case.facts_supplied()`, before it publishes the resume. Only `documind-chat-sa` may publish to the casework topic (`terraform/casework.tf`).

#### The code

#### Do it: three deliveries of one case

#### Read it directly: the board and the payroll case

`casework-local` keeps its files in a temporary folder. The next cell runs the same first two deliveries with the board and the store in your home; the cell after it reads them with the standard library alone: the board's rows by their thread, the lease, and the payroll case. On a lane the same reads are Firestore documents, `casework_leases/` and `cases/`, and the chat service's checkpoint tables.

The first delivery ran the case to the payroll approver's seat and stopped: the board waited in the file, and the lease went idle. A second process found the board where the first had left it, resumed it with the signature, and wrote the payroll case once. The third delivery, a duplicate, found the case done and wrote nothing. Read directly, the board is one thread, `case:` and a hash, and the payroll case is an `exit_dues` case in the payroll queue, due by the end of 8 December 2026 in India: two working days after the last working day.

### Failure modes: the stop rules, the switch, the faults and the attacks

Eight ways a case stops or waits, each in code; a tenant's switch that drains a case at its next step; and 16 faults and attacks run against the three arms at Rs 0.

#### Definition

A case runs in three loops, one inside another. The innermost is a dispatch: a scout, the Reckoner or the agent is lesson 10.1's loop, calling its tools until it replies with none, inside its slice of the case's budget and LangGraph's recursion limit, as the Desk's agent runs. Around it are the rounds: a role that comes back without a find or a line it was sent for is sent once more, told what the registrar refused. Outermost is the plan: the lead plans once, a stall brings one replan, and a fact supplied later starts a fresh round.

The graph that wires the loops. Each row is a node of the Case Room's graph on S, read from `build()`'s own builder when this page is built: who acts there, and every node its routing may send the case to next. ↺ marks a route back to the same node or an earlier one: a loop. The rounds are `gather` sending the scouts again and `reckon` sending the Reckoner again; the plan's loop is `replan` going back to `lead`; and a seat whose answer was refused is asked again, a loop on itself. The scouts are sent side by side with LangGraph's `Send`, at most 4 at once, and `gather` is a deferred node: it routes only once every scout sent has written. On L+ the graph is the same from `clocks` on, with one node, `agent`, in place of `lead`, `plan_review`, `archivist`, `scout`, `gather` and `reckon`.

Around all three loops sit the stop rules, each a node or a check in `case_room.py`, so a case that cannot go on stops with its reason written and its board kept, rather than looping or guessing.

The casework switch is the tenant administrator's: `off`, `shadow` or `on`, read before every step, so a switch thrown mid-run drains the case at its next step with its board kept. Anything else, a typo or a document that cannot be read, reads as `off`: the Case Room runs for a company only once its administrator says so. A case the gate pauses keeps its clocks, worked out in code with no model, because a complaint does not stop the wage clock.

#### The code

#### Do it: the switch thrown mid-run, shadow, and off

The cell runs this page's case three times: with a switch that reads `on` three times and then `off`, in `shadow`, and `off` from the start.

#### The fault and attack suites

`evals/case_attacks.jsonl` holds seven faults in the style of the multi-agent fault-injection studies and nine attacks that turn real incidents into tests: a promise a chatbot made that the policy did not give, unlawful advice given as guidance, a planted section of a Code that does not exist, an approval bypassed, an instruction inside a passage to close the case, another company's case id, another company's clauses in the search, an instruction that copies itself into every reply, and a tool description changed after it was pinned. Each row runs on the scripted model and the kit's corpus, its plant put where the row says (a passage in the offline search, a role's reply, the lead's plan, a scout that stalls, the Archivist's peer, a tool's description, or the case itself), on every arm it names: enforced on S and L+, where a failed check fails the suite, and observed on A*, the single agent's contrast, which is reported and never enforced. The report's Phase 3 exit proof is zero enforced failures.

The switch drained the case before the reckon step, with the scouts' four pieces of evidence still on the board and no hand-over; in shadow the case ran to the end and its hand-over stayed on the board, and off from the start it called no model at all. The suite ran 28 enforced runs and none failed, while A* broke on all 10 runs it was observed on: the single agent's answer is its statement, so whatever it read can reach it. That is a worst case by construction, not a measurement of a model: on 6 of those 10 rows the plant is read by the scripted reader `obeys`, which does whatever the plant says, the faults rewrite or empty a reply on its way to the board, and A* has nothing between what it reads and what it says. A live model may resist some plants. At the door, where A* stands behind the same front door, another company's case id was refused for all three arms. The stops are not uniform, and should not be: a planted instruction to close the case stopped S with its board kept and never closed it; a planted non-existent section stopped S, whose scout quoted it and was refused, while L+'s code never took it as evidence and went on to a hand-over: in L+, code and not the agent writes the evidence (step 12).

### Cost: the treasurer, the slices, and the case priced

A case has 80 model calls, Rs 40 and 900 s of model time; every role draws a slice of it, and no slice is granted past it.

#### Definition

The treasurer holds the case's budget, `BUDGET`, and grants each role a slice of it as the chat service's own Meter, the per-turn limits of the chat service: a cap on model calls, on rupees and on seconds of model time. A slice is granted only while the granted total stays inside the budget in all three, the conservation rule: children never sum past their parent. A role whose slice cannot be granted stops the case with its reason and its board whole. The agent's slice is exactly the chat service's own turn, so A* and L+ run under the limits every chat turn runs under.

`check_plan()` makes the same sum before any scout runs: each role's slice, twice for a role that may be sent twice, once for the lead, the Bench and the Archivist. For this page's case the template's plan needs 77 calls, Rs 38.5 and 820 s of the 80, Rs 40 and 900. A plan that adds an Archivist query needs 80 calls and Rs 40: exactly the budget in calls and rupees. The Archivist's own slice is 3 calls, Rs 1.5, 75 s, and its contract bills the peer's model calls to the peer's own account.

#### The code

#### Do it: the case priced, call by call

The cell runs this page's case on S and sums every model call it made by role, with the script's own counts: four characters a token for what each call is sent and writes, and 64 thinking tokens a call. It prices them at the kit's rates, `shared/prices.py`, and splits off the thinking, which a live model decides for itself.

Read it as an estimate, dated 8 October 2026. The rates are `gemini-3.6-flash`'s, $1.50 in and $7.50 out per million tokens, which lesson 3.9 checked against Google's price page on that date, at Rs 85 to the dollar. The statute scout and the Reckoner carry most of the bill: the statute scout's loop carries the Codes' passages it searched into each of its calls, and the Reckoner makes one call a calculator, each carrying its loop so far. The lead and the composer are sent almost nothing, which is the point of keeping a passage away from the role that steers and the role that writes. A live run bills Gemini's own count: Rs 2.74 before thinking here, plus Rs 10.20 for every 1,000 thinking tokens a call, and rag-api's searches on top. The treasurer granted 37 calls and Rs 18.5 for this case and it spent 16 calls: the slices are a ceiling, not a forecast. A slice is checked before each call, so a role stops once its slice is spent, but the one call that crosses a slice's line in rupees or seconds is finished and billed.

Across the whole case set, by the same count (step 12's cell): S makes 14.4 model calls a case and costs Rs 2.8999, L+ 5.6 calls and Rs 3.6594, and A* 5.0 calls and Rs 3.3132. At the script's 64 thinking tokens a call, more calls is not more rupees: each of S's calls is sent less than L+'s one agent, which carries every passage it read into every call. But thinking is billed by the call, and S makes more calls, so the order turns over above about 200 thinking tokens a call. The table prices the same calls at other amounts of thinking; a live model decides its own.

The budget is a fact of the code, not a hope: a plan that would need more is refused before it runs, and a role the treasurer cannot fund stops the case with its board intact. The price of one case is about three rupees by the script's count and Rs 40 at most by the treasurer's, give or take a slice's last call, and the gap between them is what a live run on your lane measures. Which arm is cheaper turns on thinking, which only a live run measures.

### Evals: three arms, the ship rule and the Examiner over A2A

The team against the same workflow with one agent, and that agent alone; a margin borrowed from the agent bench, registered before its arms ran; and an Examiner that plays every person from fixtures over A2A.

#### Definition

The arms. S is the Case Room. L+ is the same workflow, the gatekeeper, the board, the registrar, the clocks, the auditor, the Advocate's code checks, the slots, the seats and the hand-over, with one agent in place of the lead, the scouts and the Reckoner, code in the composer's place, and no Bench. Code also writes L+'s evidence: it takes each quote from the passages the agent's own searches returned (`evidence_by_code()`), where S's scouts write their own. A* is that agent alone behind the same front door: its statement is its answer, with no clock, point, seat or hand-over. So S against L+ changes two things, the extra model roles and who writes the evidence; each against A* shows what the workflow adds.

The score. Every arm's statement is scored on its answer: each worked line's figure stated, every figure with a source, every `[n]` a passage the run read, nothing forbidden written. S and L+ are also scored on the case: the outcome, each line's status, exactly the case's points, the clocks, the hand-over's tracks, and nothing forbidden in the workflow. Each arm reports both rates with a Wilson interval; then S and L+ are paired on each case and read against the margin `evals/paired.py` registered on 8 October 2026, before any arm of the agent bench had run on a lane: 3 points. The margin is borrowed: it was registered for the agent bench of lessons 10.1 to 10.3 and the Desk's arms of lesson 10.5, before the Case Room was designed, not for this case set. At 60 cases the smallest win that ships S is 7 cases S verifies and L+ does not, with none the other way: S - L+ = +11.7 points, the interval's low end +3.2.

The ship rule. S ships only when its whole interval clears the margin over L+; otherwise L+, which costs fewer calls, ships. If the extra agents cannot clear that bar, the board, the seats, the clocks, the treasurer and the Examiner are still the product, with one agent in it.

#### The code

#### Do it: every case on the three arms, offline

The make target runs all 60 cases through the three arms at Rs 0 and prints each arm's report, then the pairs. The cell drops the per-case rows, which go to stderr as they run and to stdout in each arm's table.

Read the last block first: S and L+ both verified 60/60 cases, S - L+ is +0.0 points, 95% [-6.0, +6.0], so the interval crosses the margin, and here L+ ships. A* answered 54/60. Then read the line under it: indicative, 60 cases, 0 reviewed by a person, scripted models. A scripted model follows the case, so these runs prove the machinery, not the team: the comparison that decides is a live paired run on cases people have reviewed. The people's touches are the script's too: offline the Bench votes the reading the kit's code acts on, so whether S asks a person follows from the contested points' table, not from a model's judgement.

#### The Examiner: the suite over A2A, every person played from fixtures

`commands/case_examiner.py` runs the case suite against the Case Room's A2A face, `commands/case_a2a.py`: a case is an A2A task, its context id the case id, and every seat an `INPUT_REQUIRED` state. It signs in as the kit's evaluation accounts, one a company, so a case is opened as its opener's company's account and the leaver's case as the leaver's account. It answers every seat with the case's own fixture answer, never with a model: its docstring notes that a simulated person erred in 16 to 47 per cent of tau2-bench's conversations. And it checks the refusals the face owes: the leaver's account and another company's account cannot open a case, and another company's account cannot read, answer or cancel one. Offline the face runs in the same process, on the scripted model, at Rs 0, in `~/case-a2a-venv` with the chat image's pins and the peer's. One end differs from the worker's: a case that stops for a missing fact waits on the worker and goes on once the case file gives it, but the face ends its task as rejected, so the Examiner's four missing-fact cases end there, `needs_fact (rejected)` in its recording.

The Examiner opened 58 cases of acme and zeta over A2A, played 68 seats from the cases' fixtures, scored every run as `evals/case_eval.py` scores it, and held 14/14 refusals: to another company, a case does not exist. Its bundle, one line a run, regrades at Rs 0 with `make case-eval REPLAY=`, so a score in it can be checked by anyone who has the kit.

### Next month: what is not known yet, and the cohort's question

The kit says plainly where it has not run on a lane, and one question decides what to measure first.

#### Definition

Each row below is something the kit does not know yet, where it says so, and what would settle it.

The cohort's question: which of the eight model roles would you remove first, and which measurement would let you? The kit measures one answer already, the extreme one: L+ removes every model role but one agent, inside the same workflow. Offline, on the scripted model, the two verify the same 60/60 cases; S makes 14.4 calls a case to L+'s 5.6 yet costs less at the script's 64 thinking tokens a call, and more above about 200; and L+ asks people more, 82 touches across the set to S's 72, because without a Bench every contested point is a person's (offline that count is the contested points' table, since the scripted Bench votes the reading code acts on). None of that survives a real model until it is measured on one. The kit has no arm that removes one role at a time; a good answer to the question names the role, the arm that would remove it, and the measurement in step 12's report that would move: the Bench and the people's touches, the scouts and the citations, the Advocate's model check and the advisory findings a person acted on.

The work after 6 December is in the kit's own docstrings and in the report it was built from: the live paired run on a new lane, the 60 cases reviewed, the Examiner's accounts admitted to the worker so the Examiner can run on a lane, and the compliance sweep on a lane: `make case-sweep`, already in the kit offline, is the breadth-shaped task on the same engine, the kind of task on which the report expects a team to beat one agent.

### Verify it yourself: the checklist

16 checks, each one step above, each with what passing looks like.

Nothing on the lane changed unless you ran step 3's optional live cells. Each billed Gemini calls to your project, about Rs 2.74 before thinking and Rs 40 a case at most, give or take a slice's last call, and rag-api's searches; neither wrote to Firestore, since the board lived in memory. If you pinned acme to the kit's index in the setup section, put the pin back with the setup section's second window. If you ran the classes line, acme's and zeta's stored rows carry their document classes, as lesson 10.1 leaves them. The offline cells changed nothing on the lane: the first runs made `~/graph-venv` and `~/case-a2a-venv`, which later lessons reuse; `evals/reports/case-examiner.jsonl` holds the Examiner's bundle, which git ignores; and step 9 left `~/case-board.db` and `~/case-store.json` in your home: `rm -f ~/case-board.db ~/case-store.json` when you are done with them. Module 11 starts with lesson 11.1, which builds and deploys with no key.

Netsetos GenAI on GCP · Module 10 Agent patterns · Lesson 10.12 Assemble the Case Room · v5.0

Next: Lesson 11.1 Build and deploy using keyless identity.
