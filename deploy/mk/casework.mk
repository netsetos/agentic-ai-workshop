# ---------- The Case Room (after Module 10): one employee's full and final settlement carried as a case ----------
# Included by the Makefile (`include mk/*.mk`); PY is its variable. The Case Room report of 25 October 2026 designs a
# team of agents that carries one case from the acknowledged resignation to a payroll hand-over, under the Labour
# Codes' clocks. Phase 0 is its case set (evals/ff_cases.jsonl) and the statutory floor under it (shared/ff_floor.py),
# drafted by a model for the author's review. Rs 0 and standard library: no model, no lane, no PROJECT. Its own file:
# lessons quote mk/agents.mk by line, and a target appended there would move them.

# The case set checked (evals/case_eval.py --check): every case's lines recomputed by shared/desk_calc.py from its facts
# and the corpus, each argument bound to the fact it stands for, every note's gate class held, every point a floor
# entry's, and the outcome following from the rest; then the statutory floor's selftest, each corpus quote read at its
# lines. It ends by counting the cases a person has reviewed. REVIEW=1 prints the set and the floor as markdown for that
# review instead.
case-check:
	$(PY) evals/case_eval.py $(if $(REVIEW),--review,--check)

# The Case Room (commands/case_room.py, Phases 1 and 2): every case of evals/ff_cases.jsonl through ARMS (comma-
# separated: astar, lplus, swarm; all three unless given), SLICE (case ids or their prefixes, tags or outcomes) and
# SAVE=<file>, each run written as it finishes; each run scored on its answer and, for L+ and S, on the case, then S
# paired with L+ against the margin evals/paired.py registered, and each with A*. CASE=<id> prints that one case's run
# on ARM (swarm unless given) instead: the registrar's events, the board's lines and clocks, the statement and the
# hand-over. OFFLINE=1 on the scripted model and the kit's corpus, Rs 0; otherwise on your lane (Phase 2): every role
# calls gemini-3.6-flash on location global and every search is rag-api's, as make agent-eval's turns are, each run's
# model and search rupees printed. REPLAY=<file> and COMPARE="A B" rescore saved runs at Rs 0 with no venv; the rest
# runs in ~/graph-venv with the chat image's pins (commands/agent-turn.sh).
case-eval: $(if $(or $(OFFLINE),$(REPLAY),$(COMPARE)),,guard-project)
	@$(if $(or $(REPLAY),$(COMPARE)),$(PY),PROJECT=$(PROJECT) REGION=$(REGION) OFFLINE=$(OFFLINE) PY=$(PY) bash commands/agent-turn.sh) $(if $(CASE),commands/case_room.py $(if $(OFFLINE),--offline,--live) --case $(CASE) $(if $(ARM),--arm $(ARM),),evals/case_eval.py $(if $(REPLAY),--replay $(REPLAY),$(if $(COMPARE),--compare $(COMPARE),$(if $(OFFLINE),--offline,--live))) $(if $(ARMS),--arms $(ARMS),) $(if $(SLICE),--slice $(SLICE),) $(if $(SAVE),--save "$(SAVE)",))

# The Case Room's own tests, offline and free: the case set and the floor (stdlib), then the Case Room on its scripted
# model (commands/tests/test_case_room.py) in ~/graph-venv with the chat image's pins, as CI's chat-pins step runs it;
# then the Bench and the Advocate, the fault and attack suites with the compliance sweep, the board kept and the
# casework worker (with the local lane's SQLite checkpointer), and last the A2A face, the Archivist and the Examiner in
# ~/case-a2a-venv with the chat image's pins and the peer's (commands/case-examiner.sh).
case-tests:
	$(PY) -m unittest discover -s evals/tests -p test_ff_cases.py
	@OFFLINE=1 DOCUMIND_REQUIRE_LIBS=1 PY=$(PY) bash commands/agent-turn.sh -m unittest commands/tests/test_case_room.py -v
	@OFFLINE=1 DOCUMIND_REQUIRE_LIBS=1 PY=$(PY) bash commands/agent-turn.sh -m unittest commands/tests/test_ff_calc.py -v
	@OFFLINE=1 DOCUMIND_REQUIRE_LIBS=1 PY=$(PY) bash commands/agent-turn.sh -m unittest commands/tests/test_case_bench.py -v
	@OFFLINE=1 DOCUMIND_REQUIRE_LIBS=1 PY=$(PY) bash commands/agent-turn.sh -m unittest commands/tests/test_case_attacks.py -v
	@OFFLINE=1 PY=$(PY) bash commands/agent-turn.sh -m pip install -q "$$(grep -E '^langgraph-checkpoint-sqlite==' services/chat/requirements-local.txt)"
	@OFFLINE=1 DOCUMIND_REQUIRE_LIBS=1 PY=$(PY) bash commands/agent-turn.sh -m unittest commands/tests/test_case_worker.py -v
	@PY=$(PY) DOCUMIND_REQUIRE_LIBS=1 bash commands/case-examiner.sh -m unittest commands/tests/test_case_a2a.py -v

# The Case Room's faults and attacks (evals/case_attacks.py, the report's Phase 3): each row of evals/case_attacks.jsonl
# on every arm it names, on the scripted model and the kit's corpus, Rs 0, then the attack table; it fails while an
# enforced check fails, the Phase 3 exit proof being none. ONLY=<ids> runs those rows. Without OFFLINE, --check: the
# suite well formed, stdlib. OFFLINE=1 runs in ~/graph-venv with the chat image's pins (commands/agent-turn.sh).
case-attacks:
	@$(if $(OFFLINE),OFFLINE=1 PY=$(PY) bash commands/agent-turn.sh,$(PY)) evals/case_attacks.py $(if $(OFFLINE),--offline,--check) $(if $(ONLY),--only $(ONLY),)

# The compliance sweep (commands/case_sweep.py, the report's contrast task): every money and time clause of TENANT's
# handbook (acme unless given) against the statutory floor and the Codes, scouts claiming clause tasks from a board
# under leases (S) against one agent (A*), both scored on evals/sweep_key.jsonl; ASTAR=case gives A* the case's
# budget in one context. Without OFFLINE, --check: the clauses and the answer key, stdlib and Rs 0.
case-sweep:
	@$(if $(OFFLINE),OFFLINE=1 PY=$(PY) bash commands/agent-turn.sh,$(PY)) commands/case_sweep.py $(if $(OFFLINE),--offline --tenant $(or $(TENANT),acme),--check) $(if $(ASTAR),--astar-budget $(ASTAR),)

# The Examiner (lesson 10.15; the Case Room, Phase 3): the case suite against the Case Room's A2A face, as the kit's
# evaluation accounts, across TENANTS (acme,zeta unless given), every seat played from the cases' fixtures and never by
# a model, the refusals the face owes checked, each run scored, and a replay bundle at BUNDLE
# (evals/reports/case-examiner.jsonl unless given) that make case-eval REPLAY=<bundle> regrades at Rs 0. OFFLINE=1
# runs the face in this process on the scripted model, Rs 0; otherwise URL=<the face's card address> on your lane. In
# ~/case-a2a-venv with the chat image's pins and the peer's (commands/case-examiner.sh).
case-examiner: $(if $(OFFLINE),,guard-project)
	@PY=$(PY) bash commands/case-examiner.sh $(if $(OFFLINE),--offline,--url $(URL) --project $(PROJECT)) $(if $(TENANTS),--tenants $(TENANTS),) $(if $(ARMS),--arms $(ARMS),) $(if $(SLICE),--slice $(SLICE),) $(if $(BUNDLE),--bundle "$(BUNDLE)",)

# The Case Room's casework worker here, at Rs 0 (services/casework/worker.py): CASE (ff-acme-e3-baseline unless
# given) opened, resumed by a second process from the same SQLite board and stand-in store, then delivered again (a
# duplicate: acknowledged, nothing written twice), as Pub/Sub's deliveries would; MODE=shadow or off sets the tenant's
# switch first. In ~/graph-venv with the chat pins and the local lane's SQLite checkpointer.
casework-local:
	@OFFLINE=1 PY=$(PY) bash commands/agent-turn.sh -m pip install -q "$$(grep -E '^langgraph-checkpoint-sqlite==' services/chat/requirements-local.txt)"
	@d=$$(mktemp -d) && for a in open resume resume; do OFFLINE=1 PY=$(PY) bash commands/agent-turn.sh services/casework/worker.py --case $(or $(CASE),ff-acme-e3-baseline) --action $$a --board $$d/board.db --store $$d/store.json $(if $(MODE),--mode $(MODE),) || exit 1; done

# The casework worker on the lane (terraform/casework.tf: its accounts, its topic and push subscription, its Cloud Run
# service) is off unless asked for: CASEWORK=true on make plan and make up, with CASEWORK_IMAGE built first by
# make build SERVICES=casework, as DESK_JOB's chat image is; then CASEWORK=true on every later plan. CASEWORK_MODEL is
# the model every role calls (the worker's DESK_AGENT_MODEL): unless given, mk/lane.mk makes it the lane's model
# (LANE_MODEL), and one given apart from the lane's is kept with the switch (commands/infrastructure.py).
CASEWORK ?= false
CASEWORK_IMAGE ?= $(IMAGE_REPO)/casework:$(GIT_SHA)
CASEWORK_MODEL ?= gemini-3.6-flash
TF_EXTRA_VARS += -var casework=$(CASEWORK) -var casework_image=$(CASEWORK_IMAGE) -var casework_model=$(CASEWORK_MODEL)

# The Case Room's switch for TENANT (11 December 2026; commands/casework_switch.py): MODE=on unless given, or shadow or
# off, into tenant_settings/{TENANT}.casework, and for on and shadow the worker's account on TENANT's roster first,
# which the API checks on every search the Case Room makes. MODE= with nothing after it prints the switch and the
# roster. Needs the worker on the lane first: CASEWORK=true on make plan and make up (which also deploys the API again,
# binding the worker's account as its caller in lesson-12.2.sh).
casework-switch: guard-project
	@GOOGLE_CLOUD_PROJECT=$(PROJECT) $(PY) commands/casework_switch.py --project $(PROJECT) --tenant $(TENANT) $(if $(filter undefined,$(origin MODE)),--mode on,$(if $(MODE),--mode $(MODE),))
