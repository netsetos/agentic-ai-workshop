# Lesson 0.6: Switch on the Desk and the Case Room: case queues, roles, three people and the casework worker

## What to run

Run one complete experiment at a time with the IDE Run/Debug button. Keep the files in the order below; do not use Run All.

The number after `demo_` is the visible HTML section number, not the demo count or Level number. Gaps mean the intervening section is reading/UI-only. Unnumbered HTML setup stays in `setup/prepare.py`. At lesson end, `setup/finish.py` runs the numbered cleanup sections and restores saved settings; completed cleanup sections are skipped.

| HTML section | File | What it demonstrates |
|---|---|---|
| setup | [setup/prepare.py](setup/prepare.py) | Before you run anything: set up the shell |
| 3 | [demo_03_the_case_queues_who_receives_each_kind_of_case.py](demo_03_the_case_queues_who_receives_each_kind_of_case.py) | The case queues: who receives each kind of case |
| 4 | [demo_04_roles_and_the_two_other_people_a_case_needs.py](demo_04_roles_and_the_two_other_people_a_case_needs.py) | Roles, and the two other people a case needs |
| 5 | [demo_05_the_case_room_s_worker_casework_true_planned_and_brought_up.py](demo_05_the_case_room_s_worker_casework_true_planned_and_brought_up.py) | The Case Room's worker: CASEWORK=true, planned and brought up |
| 6 | [demo_06_the_switch_the_worker_on_acme_s_roster_then_on.py](demo_06_the_switch_the_worker_on_acme_s_roster_then_on.py) | The switch: the worker on acme's roster, then on |
| 7 | [demo_07_one_case_end_to_end_as_three_people.py](demo_07_one_case_end_to_end_as_three_people.py) | One case end to end, as three people |

## Before starting

Select `/home/user/rag-shell-venv/bin/python`. Run `workshop_demos/setup/bootstrap.py` once and edit `workshop_demos/setup/config/settings.local.json`. The helper sets the working directory and resolves project/API settings; terminal exports are unnecessary.

The shared workshop setup and the deployed/local inputs described in the reading guide.

Each demo contains named Python functions in teaching order. Set breakpoints in those functions. Kit CLI operations stay visible as command constants; Python calls use this interpreter. Repeated session, authentication, configuration and command handling live in `workshop_demos/setup/workshop_helpers/`.

## Resume and recovery

Completed functions are saved and skipped when an unfinished demo is run again. A failed/interrupted function may have made partial changes: inspect its attempt under `workshop_demos/results/`, repair the cause, then set `RETRY_FAILED_STEP = True` in that demo to retry only unfinished functions. `REPEAT = True` deliberately replays the entire file. It is not a repair shortcut.

Manual browser actions and long asynchronous waits pause at a named checkpoint. Type `done` only after performing the action. Stopping there retains completed steps so they are not repeated on resume. This acknowledgement alone is not proof that indexing/monitoring succeeded; inspect the following read.

After upgrading from a previous layout, run the lesson's finish file first, then set this lesson number in `workshop_demos/setup/start_new_session.py` and run it. It archives evidence; it does not delete your fixtures. Old progress is never silently treated as completion of the new section files.

## Conditional recovery

- [recovery/demo_08_optional_ask_the_desk.py](recovery/demo_08_optional_ask_the_desk.py) — A router that sends each question to the handbook desk, the law desk or a person. Lesson 10.4 builds it; this is how to switch it on now. Ask the Desk needs acme's documents labelled by class (handbook, statute, guidance and the rest), a small index of example questions per route, and its switch. It is off by default, and nothing in Module 1 needs it:

## Finish and restore

- [setup/restore_settings.py](setup/restore_settings.py) — At lesson end: DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. make up pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like acme:acme_497809ff...#rag-532341da71fe, a page of null even for a PDF, and stages.retrieval_backend: rag_engine. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors. The pin back is a separate window on purpose: pasted together with the line above, it would put acme straight back on RAG Engine before the lesson began. Leave it until the lesson's last step is done.
- [setup/finish.py](setup/finish.py) — Run the listed cleanup sections in order, even after a failure; retain evidence and restore saved settings.

## Functions, observations and effects

The numbered functions below correspond to the source examples. Numerical sample output is illustrative. These files have offline/source checks; live IAM, ingestion, model output and deployed resources must be verified in your workstation.

### setup/prepare.py

DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. make up pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like acme:acme_497809ff...#rag-532341da71fe, a page of null even for a PDF, and stages.retrieval_backend: rag_engine. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors.

**`step_01_which_store_answers_acme_pin_it_to_the_kit(session)` — Before you run anything: set up the shell / Which store answers acme? Pin it to the kit's own index for this lesson**

DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. make up pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like acme:acme_497809ff...#rag-532341da71fe, a page of null even for a PDF, and stages.retrieval_backend: rag_engine. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors.

Operation: bash — run in the operator shell now, before the lesson's first step.

IDE adaptation: Save the actual previous pin before selecting vector; cleanup restores it instead of assuming rag_engine.

Expected shape, not a promised result:

```text
acme: retrieval_backend=vector
```

### demo_03_the_case_queues_who_receives_each_kind_of_case.py

acme's queues from the kit's file, with your address where the file says you@example.com. The kit ships acme's queues as a file, evals/desk/queues.acme.json, with 6 kinds in it: posh, grc, privacy, payroll, people, clause_prefixes. The POSH section names each office, hyderabad and pune, with its Internal Committee and the district's Local Committee, because the POSH Act gives every office its own committee. The file names you as you@example.com in 6 places, so copy it into your home folder with your own address instead. The target checks the whole file and refuses it whole when anything is wrong, and DRY_RUN=1 checks it without writing:

**`step_01_the_case_queues_who_receives_each_kind_of(session)` — The case queues: who receives each kind of case / The case queues: who receives each kind of case**

acme's queues from the kit's file, with your address where the file says you@example.com. The kit ships acme's queues as a file, evals/desk/queues.acme.json, with 6 kinds in it: posh, grc, privacy, payroll, people, clause_prefixes. The POSH section names each office, hyderabad and pune, with its Internal Committee and the district's Local Committee, because the POSH Act gives every office its own committee. The file names you as you@example.com in 6 places, so copy it into your home folder with your own address instead. The target checks the whole file and refuses it whole when anything is wrong, and DRY_RUN=1 checks it without writing:

Operation: bash - run in the operator shell, from the kit root.

### demo_04_roles_and_the_two_other_people_a_case_needs.py

These are the roles the kit knows, and the desks the two base roles open: make roles sets a person's roles exactly: the list you give replaces the list they had. So give yourself every role this course uses at once. payroll reads and moves payroll's cases and starts the Case Room; grc_member reads grievances and gives rulings; ic_member:hyderabad and ic_member:pune make you each office's Internal Committee member, so the POSH cases you raise while testing reach you. Lessons 5.6 and 5.8 set your roles again, with payroll still in the list. A case needs a leaver who raises it, a payroll person who starts the Case Room and is not the leaver, and a second payroll person who signs. You are the first payroll person. For the other two, use two more Google accounts you control. Which accounts can sign in depends on where your project lives (lesson 0.3, step 3). On a project inside an organization the UI's sign-in admits that organization's accounts only, so both must belong to it. On a project with no organization any Google account works once it is a test user on your consent screen, and free Gmail accounts are fine. Each needs three things: IAP's permission to open the UI, a place on acme's roster, and roles. Neither goes into ADMIN_EMAILS, which would also make them administrators and admit them to the admin dashboard.

**`step_01_roles_and_the_two_other_people_a_case_need(session)` — Roles, and the two other people a case needs / Roles, and the two other people a case needs**

These are the roles the kit knows, and the desks the two base roles open: make roles sets a person's roles exactly: the list you give replaces the list they had. So give yourself every role this course uses at once. payroll reads and moves payroll's cases and starts the Case Room; grc_member reads grievances and gives rulings; ic_member:hyderabad and ic_member:pune make you each office's Internal Committee member, so the POSH cases you raise while testing reach you. Lessons 5.6 and 5.8 set your roles again, with payroll still in the list.

Operation: bash - run in the operator shell.

**`step_02_the_second_payroll_person_and_the_leaver(session)` — Roles, and the two other people a case needs / The second payroll person and the leaver**

A case needs a leaver who raises it, a payroll person who starts the Case Room and is not the leaver, and a second payroll person who signs. You are the first payroll person. For the other two, use two more Google accounts you control. Which accounts can sign in depends on where your project lives (lesson 0.3, step 3). On a project inside an organization the UI's sign-in admits that organization's accounts only, so both must belong to it. On a project with no organization any Google account works once it is a test user on your consent screen, and free Gmail accounts are fine. Each needs three things: IAP's permission to open the UI, a place on acme's roster, and roles. Neither goes into ADMIN_EMAILS, which would also make them administrators and admit them to the admin dashboard.

Operation: bash - run in the operator shell, with your two other addresses.

### demo_05_the_case_room_s_worker_casework_true_planned_and_brought_up.py

The worker is declared only when a plan asks for it. Its image is built first, because the apply creates the Cloud Run service from it, and every agent in it calls one model: the lane's, which is gemini-3.6-flash or the LANE_MODEL lesson 0.3 had you name, unless you give CASEWORK_MODEL another: With CASEWORK=true the plan adds 14 resources from terraform/casework.tf: the worker's two accounts (one it runs as, one Pub/Sub delivers with) and their narrow grants, the topic the Desk publishes a case to with its push subscription, and the Cloud Run service with the one grant that lets Pub/Sub's account call it. Read the plan as in lesson 0.3: only create, and nothing to destroy. Then apply it with make up, which also builds and deploys the seven services again. That takes a while, and it is what binds the worker as one of the API's callers, because the API's deploy script names the worker's account and binds it once the account exists:

**`step_01_the_case_room_s_worker_casework_true_plann(session)` — The Case Room's worker: CASEWORK=true, planned and brought up / The Case Room's worker: CASEWORK=true, planned and brought up**

The worker is declared only when a plan asks for it. Its image is built first, because the apply creates the Cloud Run service from it, and every agent in it calls one model: the lane's, which is gemini-3.6-flash or the LANE_MODEL lesson 0.3 had you name, unless you give CASEWORK_MODEL another: With CASEWORK=true the plan adds 14 resources from terraform/casework.tf: the worker's two accounts (one it runs as, one Pub/Sub delivers with) and their narrow grants, the topic the Desk publishes a case to with its push subscription, and the Cloud Run service with the one grant that lets Pub/Sub's account call it. Read the plan as in lesson 0.3: only create, and nothing to destroy. Then apply it with make up, which also builds and deploys the seven services again. That takes a while, and it is what binds the worker as one of the API's callers, because the API's deploy script names the worker's account and binds it once the account exists:

Operation: bash - run in the operator shell, from the kit root.

### demo_06_the_switch_the_worker_on_acme_s_roster_then_on.py

One target, two writes: the roster first, so the switch never turns on for a worker the API would refuse. The worker searches the handbook and the law through the API, as its own account. The API admits a caller only if it may invoke the service, which step 5's deploy granted, and only if it is on the tenant's roster. make casework-switch puts the worker's account on acme's roster and then writes acme's casework switch, the way the Desk's own switches are written, with who set it and when:

**`step_01_the_switch_the_worker_on_acme_s_roster_the(session)` — The switch: the worker on acme's roster, then on / The switch: the worker on acme's roster, then on**

One target, two writes: the roster first, so the switch never turns on for a worker the API would refuse. The worker searches the handbook and the law through the API, as its own account. The API admits a caller only if it may invoke the service, which step 5's deploy granted, and only if it is on the tenant's roster. make casework-switch puts the worker's account on acme's roster and then writes acme's casework switch, the way the Desk's own switches are written, with who set it and when:

Operation: bash - run in the operator shell.

### demo_07_one_case_end_to_end_as_three_people.py

The leaver raises it, you start it, the second payroll person signs it, and the leaver sees the hand-over. Keep three browser profiles open, one per account. Each step below says whose it is.

**`step_01_one_case_end_to_end_as_three_people(session)` — One case end to end, as three people / One case end to end, as three people**

The leaver raises it, you start it, the second payroll person signs it, and the leaver sees the hand-over. Keep three browser profiles open, one per account. Each step below says whose it is.

Operation: bash - run in the operator shell: the same cases, from the shell.

### recovery/demo_08_optional_ask_the_desk.py

A router that sends each question to the handbook desk, the law desk or a person. Lesson 10.4 builds it; this is how to switch it on now. Ask the Desk needs acme's documents labelled by class (handbook, statute, guidance and the rest), a small index of example questions per route, and its switch. It is off by default, and nothing in Module 1 needs it:

**`step_01_optional_ask_the_desk(session)` — Optional: Ask the Desk / Optional: Ask the Desk**

A router that sends each question to the handbook desk, the law desk or a person. Lesson 10.4 builds it; this is how to switch it on now. Ask the Desk needs acme's documents labelled by class (handbook, statute, guidance and the rest), a small index of example questions per route, and its switch. It is off by default, and nothing in Module 1 needs it:

Operation: bash - run in the operator shell, only if you want Ask the Desk now.

### setup/restore_settings.py

At lesson end: DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. make up pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like acme:acme_497809ff...#rag-532341da71fe, a page of null even for a PDF, and stages.retrieval_backend: rag_engine. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors. The pin back is a separate window on purpose: pasted together with the line above, it would put acme straight back on RAG Engine before the lesson began. Leave it until the lesson's last step is done.

**`step_01_which_store_answers_acme_pin_it_to_the_kit(session)` — Before you run anything: set up the shell / Which store answers acme? Pin it to the kit's own index for this lesson**

DocuMind can answer a tenant's questions from four stores: its own Vector Search index (the ANN tier), the Firestore rung beneath it, or two managed mirrors, Vertex AI RAG Engine and Vertex AI Search. make up pins acme to RAG Engine and zeta to Vertex AI Search so every store the course teaches is exercised. A managed store holds the text of every current version, but not the kit's addresses: its citations come back with ids like acme:acme_497809ff...#rag-532341da71fe, a page of null even for a PDF, and stages.retrieval_backend: rag_engine. This lesson is about the kit's own rows, so point acme at them for the duration and put the pin back at the end. Module 2 compares the four stores; Module 7 studies the mirrors. The pin back is a separate window on purpose: pasted together with the line above, it would put acme straight back on RAG Engine before the lesson began. Leave it until the lesson's last step is done.

Operation: bash — run in the operator shell when you finish the lesson, not now.

IDE adaptation: Run at lesson end despite its early HTML position, as the source label explicitly instructs.

### setup/finish.py

Run the listed cleanup sections in order, even after a failure; retain evidence and restore saved settings.

## Source and coverage

[Reading guide](GUIDE.md) retains explanatory prose and UI instructions from the lesson's main page, `Netsetos_GCP_Capstone_0.6_Desk_Case_Room_WIX.html`. All 28 original windows are accounted for in `lesson_map.json`: executable steps, shared setup, or read-only examples. Reviewed source: `46932827f756c670d344af9c5e37fc491d65a24b`.

Source line numbers refer to the teaching HTML before generated IDE-link blocks. Use the numbered section anchor/heading to find the example in the rendered page; its link opens this same learner file.
