# Reference commands extracted from 12.8 (GCP_Capstone_12.8_IntegrateSurfaces.ipynb).
# NOT run automatically. Review, set $PROJECT / $GIT_SHA, then run by hand
# or via the Makefile live-tier targets. See deploy/README.md.

# ---- DEPLOY ----
# 1. The image, from the deploy/ context - the same config as rag-api, another Dockerfile.
gcloud builds submit --config=cloudbuild.yaml \
  --substitutions=_IMAGE=${REGION:-us-central1}-docker.pkg.dev/$PROJECT/documind/chat:$GIT_SHA,_DOCKERFILE=services/chat/Dockerfile .

# 2. The service. The Makefile fills two variables (deploy-services), and the expansions below are ${VAR-default}
#    rather than ${VAR:-default} so a value set to the empty string stays empty:
#    CHAT_SQL_FLAGS  --add-cloudsql-instances + --set-secrets mount the DSN Terraform wrote (cloudsql.tf) - the
#                    Cloud SQL checkpointer, always (15 September 2026: one shape). CHECKPOINT_DSN=memory is still
#                    a valid value for a laptop - the in-memory checkpointer agent.py logs as "tests only",
#                    because a conversation dies with the instance (8.5) - and no deployment uses it.
#    CHAT_EXTRA_ENV  extra environment for the service, empty on the lane.
#    DOCUMIND_PROFILE=gcp is stated so agent.py's local bypass is unreachable. IAP_AUDIENCE lists
#    this surface AND the UI: the UI forwards the person's assertion when its brain radio calls
#    this service (12.4), and that assertion was minted for the UI's audience. SELF_URL is the
#    bearer leg: an agent, make smoke-chat or 8.7's notebook calls with an ID token minted for this
#    URL and no assertion, shared/iap.identity verifies it, and the roster still decides.
#    RAG_TIMEOUT_S=90 is 7.2's finding - a cold API takes longer than the tool layer's default.
#    DOCUMIND_BRAIN is the default brain; GOOGLE_GENAI_USE_VERTEXAI is for the ADK brain.
#    CHAT_MODEL and DESK_AGENT_MODEL (11 December 2026) are the lane's model, LANE_MODEL in mk/lane.mk: every brain's
#    and the Desk agents'. A project Google has not opened gemini-3.6-flash to answers it with a 404.
gcloud run deploy documind-chat \
  --image=${REGION:-us-central1}-docker.pkg.dev/$PROJECT/documind/chat:$GIT_SHA \
  --region=${REGION:-us-central1} --platform=managed \
  --no-allow-unauthenticated \
  --memory=1Gi --cpu=1 --concurrency=20 --timeout=300 \
  --min-instances=0 --max-instances=10 \
  --service-account=documind-chat-sa@$PROJECT.iam.gserviceaccount.com \
  ${CHAT_SQL_FLAGS---add-cloudsql-instances=$PROJECT:${REGION:-us-central1}:documind-checkpoint --set-secrets=CHECKPOINT_DSN=documind-checkpoint-dsn:latest} \
  --set-env-vars="^|^GOOGLE_CLOUD_PROJECT=$PROJECT|DOCUMIND_PROFILE=gcp|RAG_API_URL=https://documind-api-$PROJECT_NUMBER.${REGION:-us-central1}.run.app|SELF_URL=https://documind-chat-$PROJECT_NUMBER.${REGION:-us-central1}.run.app|RAG_TIMEOUT_S=90|DOCUMIND_BRAIN=langchain|GOOGLE_GENAI_USE_VERTEXAI=1|GOOGLE_CLOUD_LOCATION=global|AUDIT_BUCKET=$PROJECT-audit|IAP_AUDIENCE=/projects/$PROJECT_NUMBER/locations/${REGION:-us-central1}/services/documind-chat,/projects/$PROJECT_NUMBER/locations/${REGION:-us-central1}/services/documind-ui|CHAT_MODEL=${LANE_MODEL:-gemini-3.6-flash}|DESK_AGENT_MODEL=${LANE_MODEL:-gemini-3.6-flash}${CHAT_EXTRA_ENV-}"

# 2b. Who may call it (12 September 2026): the UI's account - the brain radio on the chat page posts here as
#     ui-sa with the person's assertion (12.4) - and the eval gate's outsider, which make smoke-chat sends to
#     /v1/chat to see the ROSTER's 403 and not the network's. Bound here, on the service, because the
#     project-wide roles/run.invoker both accounts used to carry (sa.tf) admitted them to every service, the
#     A2A peer included. sa.tf's caller graph is the list; the gate check_authz.py compares this loop with it.
#     The DocuMind Desk (workshop lesson 5.6) adds six: the five eval accounts its live checks call as, each a
#     person on one tenant's roster (make smoke-cases), and the Google Chat bridge's account, on no roster. Terraform
#     creates the six (terraform/desk.tf), the bridge's only on a lane planned with GCHAT_DOOR=true; the loop names
#     each that does not exist yet and binds the others, so deploy chat again once the door is on. AUDIT_BUCKET above
#     is where the case queue's events are written.
for who in documind-ui-sa documind-outsider-sa \
           documind-evalacme-sa documind-evalzeta-sa documind-evalglobex-sa documind-evalleaver-sa documind-evalgrc-sa \
           documind-gchat-sa; do
  gcloud iam service-accounts describe "$who@$PROJECT.iam.gserviceaccount.com" --project=$PROJECT >/dev/null 2>&1 \
    || { echo ">> $who does not exist yet (terraform/desk.tf: make plan up; documind-gchat-sa only with GCHAT_DOOR=true) - not bound"; continue; }
  gcloud run services add-iam-policy-binding documind-chat \
    --region=${REGION:-us-central1} --project=$PROJECT \
    --member="serviceAccount:$who@$PROJECT.iam.gserviceaccount.com" --role=roles/run.invoker --quiet
done

# 3. The one-time checkpoint migration (8.5: setup() takes exclusive locks - a job, never startup). deploy creates the
#    job or updates it to this commit's image (21 October 2026): create printed "ERROR: ... already exists" on every
#    make up after the first, and left the job on the first build's image.
gcloud run jobs deploy documind-checkpoint-setup \
  --image=${REGION:-us-central1}-docker.pkg.dev/$PROJECT/documind/chat:$GIT_SHA \
  --region=${REGION:-us-central1} --service-account=documind-chat-sa@$PROJECT.iam.gserviceaccount.com \
  --set-cloudsql-instances=$PROJECT:${REGION:-us-central1}:documind-checkpoint \
  --set-secrets=CHECKPOINT_DSN=documind-checkpoint-dsn:latest \
  --command=python --args=migrate.py
gcloud run jobs execute documind-checkpoint-setup --region=${REGION:-us-central1} --wait

# 4. NO IAP in front of the chat service (16 October 2026). Every caller is a service: the UI's Chat and Desk pages
#    call as ui-sa, the eval accounts and make smoke-chat with their own ID tokens. IAP in front of it refused
#    ui-sa (no IAP access role) before the code ran, so the Desk page said it could not confirm who you are, and
#    an IAP it let through would replace the forwarded assertion with one naming ui-sa. The service stays private:
#    --no-allow-unauthenticated, the invoker list above, the assertion verified for IAP_AUDIENCE, and the roster.
#    --no-iap also turns off an IAP an earlier version of this script switched on.
gcloud beta run services update documind-chat --region=${REGION:-us-central1} --no-iap

