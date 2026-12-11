# ---------- The lane's own bring-up and teardown guards (Module 0: lessons 0.3 and 0.4, 20 October 2026) ----------
# Included by the Makefile (`include mk/*.mk`): PROJECT, REGION, PY and TF_DIR are its variables. make up runs the
# first two, make down-services depends on the third; each recipe is one line of a script under commands/, which runs
# the same way without make. Found on a new lane in an organization project, run end to end from WSL.

# The account Cloud Build runs as, given exactly what a build needs before make build (lesson 0.3's recovery grants).
build-access: guard-project
	@PROJECT=$(PROJECT) REGION=$(REGION) SLM_REGION=$(SLM_REGION) bash commands/build-access.sh

# The views make up applies, deferred until the log sink's table exists (it appears after the API's first answer).
bq-views-when-ready: guard-project
	@PROJECT=$(PROJECT) bash commands/bq-views-when-ready.sh

# make down's region, checked against the one this clone prepared PROJECT's lane in, before anything is deleted.
down-region: guard-project
	@PROJECT=$(PROJECT) REGION=$(REGION) PY=$(PY) TF_DIR=$(TF_DIR) bash commands/down-region.sh

# The ingest worker's inline ceiling (11 December 2026; services/ingest/main.py MAX_INLINE_PAGES, which
# deploy-services passes to commands/lesson-12.5.sh): with the batch job declared, the corpus's long Acts take the
# batch lane instead of timing out inline at 600 s; without it, 250 as before.
MAX_INLINE_PAGES ?= $(if $(filter true,$(BATCH_JOB)),60,250)

# The lane's model (11 December 2026): the one name every service calls on location global. deploy-services hands it
# to chat and the Desk's agents (CHAT_MODEL, DESK_AGENT_MODEL), the ingest worker's captions (GEN_MODEL) and the A2A
# peer (AGENT_MODEL). Google answers gemini-3.6-flash with a 404 on a project it has not opened the model to, and
# that lane deploys cleanly and cannot answer a question: make preflight calls the model once and says so. Plan such
# a lane with LANE_MODEL=gemini-3.1-flash-lite; the apply keeps the name in terraform/lane-switches.mk, read below,
# and make up deploys every service with it. No resource reads terraform's lane_model: the plan carries it to the apply.
LANE_MODEL ?= gemini-3.6-flash
TF_EXTRA_VARS += -var lane_model=$(LANE_MODEL)
# The API's two names (the Makefile's GENERATOR_MODEL and RAG_MODEL_BASE) and the Case Room's (mk/casework.mk) are the
# lane's model too, unless one was given on the command line or in the environment: origin says file only for a
# default a makefile set.
ifeq ($(origin GENERATOR_MODEL),file)
GENERATOR_MODEL = $(LANE_MODEL)
endif
ifeq ($(origin RAG_MODEL_BASE),file)
RAG_MODEL_BASE = $(LANE_MODEL)
endif
ifeq ($(origin CASEWORK_MODEL),file)
CASEWORK_MODEL = $(LANE_MODEL)
endif

# The switches the last apply on this checkout's lane was made with, and the Case Room's image once it is on
# (commands/infrastructure.py writes the file after every apply): read last, so the next make plan keeps them and the
# plan check has nothing to refuse. A switch given on the command line still wins. Keep it last here: mk/lane.mk is included after agents.mk and casework.mk.
-include $(TF_DIR)/lane-switches.mk
