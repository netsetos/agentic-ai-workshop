# Lesson 0.6: source reading guide

Read this beside the section-numbered demo files. The prose below follows the main HTML;
its terminal setup is replaced by the documented Python setup. Read-only code
and sample output are not executable steps. Sample values are not live results.

Source: the lesson's main page, `Netsetos_GCP_Capstone_0.6_Desk_Case_Room_WIX.html`, reviewed at blob `c639544d7b34589213d1f65b64e03f29cf718ae8`. Learners read that page on the course site; this guide keeps its prose.

Lessons 0.3 to 0.5 left a lane that answers questions with citations. This lesson gives it the rest of its job. The Desk sends what needs a person to the team your company names. The Case Room works out a leaver's full and final settlement with a team of agents, and a second payroll person signs before anything is handed over. Everything below is the kit's own targets, run as they are, and every switch you turn on stays on for the rest of the course.

- What the Desk and the Case Room need

- The words: queue, role, roster, switch, sign-off

- Before you run anything: set up the shell

- The case queues: who receives each kind of case

- Roles, and the two other people a case needs

- The Case Room's worker: CASEWORK=true, planned and brought up

- The switch: the worker on acme's roster, then on

- One case end to end, as three people

- Optional: Ask the Desk

- Verify it yourself: the checklist

You give acme its case queues and yourself the roles that read them, add two Google accounts as the other people a settlement needs, bring the Case Room's worker up, switch it on, and carry one leaver's dues case from the Desk to a signed hand-over.

### What the Desk and the Case Room need

Two parts of DocuMind that a deploy alone does not finish: both act on behalf of people, so they need to know who the people are.

A question about the handbook needs only documents. A grievance, a request for your personal data or a leaver's unpaid dues needs a person: someone in the company who must receive it, by name, within a date the law or the company sets. The Desk is the part of DocuMind that sends those to the right people, and it cannot do that until the company has said who they are. That is the case queues, one company setting written from a file.

People act on a case through their roles. A payroll person sees the payroll queue's cases and may move them along; a member of the Grievance Redressal Committee sees grievances; each office's Internal Committee members see that office's POSH cases and nobody else does. The lane starts with everyone as a plain employee, so the roles are yours to give.

The Case Room is the part that works out a leaver's settlement: notice, leave encashment, gratuity, final wages and any deduction, each figure tied to the handbook clause or the section of law behind it. It runs as its own worker, off unless the lane is planned with it, and it is careful about people. The payroll person who starts a case cannot be the leaver, and a second payroll person must sign before the case is handed over. A contested deduction also waits for a ruling from a committee member. So a case needs three different people at least, and that is why you will add two Google accounts.

A company's front office and back office. The reception desk keeps a list of which department takes which kind of request (the case queues). Staff badges open only the doors their job needs (the roles). In the back office, an accountant prepares a leaver's final settlement from the file and the rule book (the Case Room), and a second accountant countersigns the cheque before it goes out (the sign-off). The building itself was ready yesterday; today the company fills in the list, hands out the badges and opens the back office.

The left column is the Desk's, the middle the Case Room's, the right the people a settlement needs. Nothing on the right works until the middle is done, and nothing in the middle works until the left is done: the Case Room only takes a case that reached the payroll queue.

### The words: queue, role, roster, switch, sign-off

Nine words this lesson uses in one sense each.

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

### The case queues: who receives each kind of case

acme's queues from the kit's file, with your address where the file says `you@example.com`.

The kit ships acme's queues as a file, `evals/desk/queues.acme.json`, with 6 kinds in it: `posh`, `grc`, `privacy`, `payroll`, `people`, `clause_prefixes`. The POSH section names each office, hyderabad and pune, with its Internal Committee and the district's Local Committee, because the POSH Act gives every office its own committee. The file names you as `you@example.com` in 6 places, so copy it into your home folder with your own address instead. The target checks the whole file and refuses it whole when anything is wrong, and `DRY_RUN=1` checks it without writing:

The last command prints what is stored and ends with `not_readers`: the people a queue names who hold no role that reads it yet. Right now your own address is among them, because the lane made you a plain employee. The next step fixes that.

### Roles, and the two other people a case needs

Your roles set exactly, then a second payroll person and a leaver: two more Google accounts of your own.

These are the roles the kit knows, and the desks the two base roles open:

`make roles` sets a person's roles exactly: the list you give replaces the list they had. So give yourself every role this course uses at once. `payroll` reads and moves payroll's cases and starts the Case Room; `grc_member` reads grievances and gives rulings; `ic_member:hyderabad` and `ic_member:pune` make you each office's Internal Committee member, so the POSH cases you raise while testing reach you. Lessons 5.6 and 5.8 set your roles again, with `payroll` still in the list.

#### The second payroll person and the leaver

A case needs a leaver who raises it, a payroll person who starts the Case Room and is not the leaver, and a second payroll person who signs. You are the first payroll person. For the other two, use two more Google accounts you control. Which accounts can sign in depends on where your project lives (lesson 0.3, step 3). On a project inside an organization the UI's sign-in admits that organization's accounts only, so both must belong to it. On a project with no organization any Google account works once it is a test user on your consent screen, and free Gmail accounts are fine. Each needs three things: IAP's permission to open the UI, a place on acme's roster, and roles. Neither goes into `ADMIN_EMAILS`, which would also make them administrators and admit them to the admin dashboard.

On a project without an organization, the UI's sign-in uses your own OAuth client from lesson 0.3. While its consent screen is in testing, it admits only the test users it lists, and IAP's permission alone does not get past it. Add both addresses as test users on the consent screen (Google Auth Platform, Audience), then sign in again.

Sign in to the UI as each of the three in turn, each in its own browser profile or a private window, and open the Desk. You see your inbox, with the payroll, grievance and POSH queues. The second payroll person sees the payroll inbox. The leaver sees no inbox at all, only Tell the Desk, Raise a case and Your cases.

### The Case Room's worker: CASEWORK=true, planned and brought up

Its image first, then a plan with the switch on, the apply, and the memory that keeps the switch on.

The worker is declared only when a plan asks for it. Its image is built first, because the apply creates the Cloud Run service from it, and every agent in it calls one model: the lane's, which is `gemini-3.6-flash` or the `LANE_MODEL` lesson 0.3 had you name, unless you give `CASEWORK_MODEL` another:

With `CASEWORK=true` the plan adds 14 resources from `terraform/casework.tf`: the worker's two accounts (one it runs as, one Pub/Sub delivers with) and their narrow grants, the topic the Desk publishes a case to with its push subscription, and the Cloud Run service with the one grant that lets Pub/Sub's account call it. Read the plan as in lesson 0.3: only `create`, and nothing to destroy. Then apply it with `make up`, which also builds and deploys the seven services again. That takes a while, and it is what binds the worker as one of the API's callers, because the API's deploy script names the worker's account and binds it once the account exists:

The apply wrote `terraform/lane-switches.mk`. The Makefile reads it last, so every later `make plan`, in this lesson's shell or a new one, keeps the batch job from lesson 0.3 and the worker from this step, pinned to the image you just built. Without it, a later plan that forgot `CASEWORK=true` would want to delete the worker, and the kit's plan check would refuse it. A switch given on the command line still wins over the file.

### The switch: the worker on acme's roster, then on

One target, two writes: the roster first, so the switch never turns on for a worker the API would refuse.

The worker searches the handbook and the law through the API, as its own account. The API admits a caller only if it may invoke the service, which step 5's deploy granted, and only if it is on the tenant's roster. `make casework-switch` puts the worker's account on acme's roster and then writes acme's casework switch, the way the Desk's own switches are written, with who set it and when:

`MODE=shadow` runs a case and hands nothing over, which is how a company would try it first; `MODE=off` stops new cases and drains an open one at its next step; `MODE=` with nothing after it only prints the state. The Desk reads the switch to decide whether to offer the Case Room at all:

### One case end to end, as three people

The leaver raises it, you start it, the second payroll person signs it, and the leaver sees the hand-over.

Keep three browser profiles open, one per account. Each step below says whose it is.

- The leaver. On the Desk, tell it My final salary has not been paid since I left. The fixed reply quotes the Code on Wages and offers Ask about money owed after leaving. Take it, write what is owed in your own words, give the last working day, check the draft (it goes to Payroll, with the company's target date) and send it. Note the reference.

- You, payroll. Open Your inbox and the case. Move it to Acknowledged, then open Start the Case Room on this case. Confirm every fact it asks for: what ended the employment, the last working day (already filled in), the day the resignation was acknowledged, the grade as the handbook names it (for example `E3`), the state, the monthly wage, the years and months of service, the leave balance, and whether the leaver was confirmed, on probation, a manager or on a fixed term. Start it.

- Wait. The case shows Being worked out, then, after a few minutes, Waiting for a second payroll person to sign. The worker's lead agent planned the work, two scouts found the handbook clauses and the sections of law, the reckoner worked out each figure with calculators, the auditor and the clock keeper checked them in code, and the composer and the Advocate wrote the statement and its notes.

- The second payroll person. Open the inbox and the case. Read the statement: each figure with the clause or section behind it, what is paid now, what waits for a ruling, and any finding that blocks the hand-over. Sign it.

- The leaver. Under Your cases, the case now says it was handed over to payroll, with the payroll case's reference.

You started the case, so you cannot sign it, and the leaver can neither start nor sign their own: the Desk does not offer the buttons to the wrong person, and the service refuses them anyway. A case with a contested deduction also waits for a ruling, which your `grc_member` role lets you give under Rulings. Lesson 10.12 opens the Case Room up agent by agent, with its trace and its cost.

### Optional: Ask the Desk

A router that sends each question to the handbook desk, the law desk or a person. Lesson 10.4 builds it; this is how to switch it on now.

Ask the Desk needs acme's documents labelled by class (handbook, statute, guidance and the rest), a small index of example questions per route, and its switch. It is off by default, and nothing in Module 1 needs it:

### Verify it yourself: the checklist

Each claim this page makes, the command or screen that shows it, and what a pass looks like.

acme has its case queues, with your address as each queue's contact. You hold the roles `employee,payroll,grc_member,ic_member:hyderabad,ic_member:pune`. Two more people can open the UI through IAP, sit on acme's roster and hold their roles: a second payroll person and a leaver. The Case Room's 14 resources exist, including its worker on Cloud Run, and `terraform/lane-switches.mk` keeps them, and the batch job, in every later plan. The API admits the worker's account, acme's roster lists it, and acme's casework switch is on. One exit-dues case and its signed hand-over sit in Firestore.
