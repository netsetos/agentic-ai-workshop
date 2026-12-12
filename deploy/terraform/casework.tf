# The Case Room's casework worker (after Module 10; the Case Room report's Phase 3): what documind-casework runs on.
# services/casework/ is the worker. Pub/Sub pushes it one case message at a time, {tenant, case_id, action}; it holds
# the case's lease in Firestore (services/casework/leases.py, the Google Chat bridge's claims pattern), runs the Case
# Room's graph on the board the chat service's Cloud SQL checkpointer keeps (commands/case_board.py), projects each step
# into the case's queue record, and writes the payroll hand-over once. A message holds no fact, note or name: a case's
# content is its case file, in Firestore.
#
# Off by default: CASEWORK=true on make plan / make up declares the worker's two accounts and their roles, the work
# topic and its push subscription; with CASEWORK_IMAGE (REGION-docker.pkg.dev/PROJECT/documind/casework:SHA, once make
# build has pushed it) also the Cloud Run service and its one invoker, as desk.tf's job waits for its image. Both
# variables are declared in variables.tf. Without them nothing here exists. Once on, keep CASEWORK=true on every later
# plan, or the plan would delete the worker and make plan's guard refuses it.
#
# Who may do what:
#   - documind-casework-sa runs the worker: Gemini (aiplatform.user), its own rows (logging.logWriter) and traces
#     (cloudtrace.agent: services/casework/main.py's tracing()), the case files,
#     leases, queue records and tenant_settings in the default database and no other (datastore.user, conditioned),
#     the checkpoint database's connector (cloudsql.client) and that database's one DSN secret. Not roles/run.invoker
#     on documind-api: invokers are bound by each service's deploy script, as sa.tf's caller graph lists them
#     (lesson-12.2.sh binds this account once it exists), and rag-api answers the worker's searches only once the
#     account is also on the case tenant's roster (make casework-switch puts it there).
#   - Pub/Sub mints the push token as a second account, documind-caseworkpush-sa, which holds no project role and can
#     reach the worker and nothing else (gchat.tf's pattern); only Pub/Sub's service agent may mint as it.
#   - The service also serves the Case Room's A2A face at /a2a (services/casework/main.py), and Cloud Run admits only
#     the push account to it as to /work. No other invoker is bound here: the Examiner's evaluation accounts are
#     callers of documind-chat alone in sa.tf's caller graph (tools/check_authz.py), and an edge to this service for
#     them is the author's decision. The Archivist is no caller of documind-agent either, so the worker sets no
#     PEER_URL and a live case's Archivist query is refused, with the auditor's archivist_down finding to a person.
#   - documind-chat-sa publishes, and nobody else is granted to (tools/check_authz.py): the Desk's two human steps
#     (services/chat/casework_desk.py) send a case's open, when a payroll person starts the Case Room on it, and its
#     resume, when a second payroll person signs. roles/pubsub.publisher on this topic only, never project-wide. It is
#     the chat service's account because that service verifies the person (the IAP assertion the UI forwards), writes
#     the case file, and holds the four-eyes rule; the UI's account renders pages and writes no case, and the worker
#     never publishes its own work. An operator may still publish as the project's owner.
# Nothing here bills while idle: the service scales to zero, and the topic holds a message for a day at most.
#
# Field names marked "from memory" below are checked by terraform validate and terraform plan; a lane proof (make plan
# up CASEWORK=true CASEWORK_IMAGE=..., a case published, then make down) checks what they do.

locals {
  # Cloud Run's deterministic URLs, as gchat.tf's local.gchat_url: the push token's audience is the worker's URL, not
  # /work, and it is the worker's SELF_URL. rag-api's is built the same way (commands/agent-turn.sh).
  casework_url     = "https://documind-casework-${data.google_project.current.number}.${var.region}.run.app"
  casework_rag_url = "https://documind-api-${data.google_project.current.number}.${var.region}.run.app"
  casework_service = var.casework && var.casework_image != ""
}

resource "google_service_account" "casework" {
  count        = var.casework ? 1 : 0
  account_id   = "documind-casework-sa"
  display_name = "DocuMind casework worker: the Case Room's cases, one Pub/Sub message at a time"
}

resource "google_service_account" "caseworkpush" {
  count        = var.casework ? 1 : 0
  account_id   = "documind-caseworkpush-sa"
  display_name = "DocuMind casework worker: Pub/Sub's push identity (no project role)"
}

resource "google_project_iam_member" "casework_logs" {
  count   = var.casework ? 1 : 0
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.casework[0].email}"
}

resource "google_project_iam_member" "casework_trace" {
  count   = var.casework ? 1 : 0
  project = var.project_id
  role    = "roles/cloudtrace.agent"
  member  = "serviceAccount:${google_service_account.casework[0].email}"
}

resource "google_project_iam_member" "casework_vertex" {
  count   = var.casework ? 1 : 0
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.casework[0].email}"
}

# roles/datastore.user on the default database only: the case files (casework/), the leases (casework_leases/), the
# queue records it projects into and the hand-over it writes (cases/), and the switch it reads (tenant_settings/). The
# condition keeps it out of documind-gchat, the Google Chat bridge's claims. That an IAM condition on a Firestore
# database's resource name validates is from memory, as in gchat.tf: terraform plan and the lane proof check it.
resource "google_project_iam_member" "casework_firestore" {
  count   = var.casework ? 1 : 0
  project = var.project_id
  role    = "roles/datastore.user"
  member  = "serviceAccount:${google_service_account.casework[0].email}"

  condition {
    title       = "documind-casework-default-database"
    description = "The case files, leases, case queue and tenant settings: the default database, and no other"
    expression  = "resource.name == \"projects/${var.project_id}/databases/(default)\""
  }
}

# The board: the connector authenticates the account with this role (cloudsql.tf's chat_sql_client), and the DSN is
# the chat service's own secret, read by this account and no wider.
resource "google_project_iam_member" "casework_sql_client" {
  count   = var.casework ? 1 : 0
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.casework[0].email}"
}

resource "google_secret_manager_secret_iam_member" "casework_dsn" {
  count     = var.casework ? 1 : 0
  secret_id = google_secret_manager_secret.checkpoint_dsn.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.casework[0].email}"
}

# The work topic: one message per case action. Its messages are stored in India (message_storage_policy, from memory,
# as gchat.tf's) and hold a tenant, a case id and an action, nothing else.
resource "google_pubsub_topic" "casework" {
  count = var.casework ? 1 : 0
  name  = "documind-casework"

  message_storage_policy {
    allowed_persistence_regions = [var.india_region]
  }
}

# The one publisher: the chat service, for the Desk's start and sign-off (see the header), on this topic alone, as
# gchat.tf grants the Google Chat bridge its own topic.
resource "google_pubsub_topic_iam_member" "chat_publishes_casework" {
  count  = var.casework ? 1 : 0
  topic  = google_pubsub_topic.casework[0].id
  role   = "roles/pubsub.publisher"
  member = "serviceAccount:${google_service_account.chat.email}"
}

# Pub/Sub mints the push token as documind-caseworkpush-sa, which takes this grant to Pub/Sub's own service agent, on
# this account and no other (gchat.tf's and eventarc.tf's pattern).
resource "google_service_account_iam_member" "pubsub_mints_caseworkpush_token" {
  count              = var.casework ? 1 : 0
  service_account_id = google_service_account.caseworkpush[0].name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-pubsub.iam.gserviceaccount.com"
}

resource "google_pubsub_subscription" "casework_push" {
  count = var.casework ? 1 : 0
  name  = "documind-casework-push"
  topic = google_pubsub_topic.casework[0].name

  push_config {
    push_endpoint = "${local.casework_url}/work"
    oidc_token {
      service_account_email = google_service_account.caseworkpush[0].email
      audience              = local.casework_url # from memory
    }
  }

  # A busy lease, a switch that cannot be read and a delivery out of time are each a 503: ten seconds, doubling to a
  # minute, and the next delivery goes on from the board. No dead-letter topic: the worker acknowledges a case whose
  # deliveries failed five times in a row itself, and says so in the case's queue record (services/casework/worker.py).
  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "60s"
  }
  # As gchat.tf's: an empty ttl means the subscription never expires on a quiet lane.
  expiration_policy {
    ttl = ""
  }
  # The most Pub/Sub allows. A delivery asks for a drain after 400 s and the step running then ends within 110 s
  # (worker.py's WORK_BUDGET_S and STEP_MAX_S), inside this and the service's timeout below.
  ack_deadline_seconds       = 600
  message_retention_duration = "86400s" # a day: a message names a case and holds nothing else
  depends_on                 = [google_service_account_iam_member.pubsub_mints_caseworkpush_token]
}

# The worker, on the image make build pushes (services/casework/Dockerfile). The board's DSN is the chat service's
# secret, mounted as CHECKPOINT_DSN, and the connector's socket is at /cloudsql (cloudsql.tf), as the chat service
# mounts them (commands/lesson-12.8.sh).
resource "google_cloud_run_v2_service" "casework" {
  count               = local.casework_service ? 1 : 0
  name                = "documind-casework"
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL" # IAM admits the push account alone, and the code checks its token
  deletion_protection = false                 # make down removes it

  template {
    service_account                  = google_service_account.casework[0].email
    timeout                          = "600s" # the push subscription's ack deadline
    max_instance_request_concurrency = 1      # one delivery at a time: it holds a case's lease
    scaling {
      min_instance_count = 0
      max_instance_count = 4
    }
    volumes {
      name = "cloudsql"
      cloud_sql_instance {
        instances = [google_sql_database_instance.checkpoint.connection_name]
      }
    }
    containers {
      image = var.casework_image
      resources {
        limits = {
          cpu    = "1"
          memory = "1Gi"
        }
      }
      volume_mounts {
        name       = "cloudsql"
        mount_path = "/cloudsql"
      }
      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }
      env {
        name  = "DOCUMIND_PROFILE"
        value = "gcp"
      }
      env {
        name  = "SELF_URL"
        value = local.casework_url
      }
      env {
        name  = "RAG_API_URL"
        value = local.casework_rag_url
      }
      # Every role's model (services/chat/desk_routes.py AGENT_MODEL, commands/case_room.py MODEL): CASEWORK_MODEL on
      # make plan, for a project that cannot call gemini-3.6-flash.
      env {
        name  = "DESK_AGENT_MODEL"
        value = var.casework_model
      }
      env {
        name = "CHECKPOINT_DSN"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.checkpoint_dsn.secret_id
            version = "latest"
          }
        }
      }
    }
  }

  # scaling (11 December 2026): Cloud Run fills the service's own scaling block with zeros that this file does not
  # declare, and every plan after the apply wanted to set them to null: make up's drift check said so on each lane the
  # worker was added to. The template's scaling above is the one this file sets.
  lifecycle {
    ignore_changes = [client, client_version, scaling]
  }
  depends_on = [google_secret_manager_secret_iam_member.casework_dsn, google_project_iam_member.casework_sql_client]
}

# Who may call it: Pub/Sub's push account, and nobody else (the A2A face at /a2a included; see the header).
resource "google_cloud_run_v2_service_iam_member" "casework_push_invoker" {
  count    = local.casework_service ? 1 : 0
  name     = google_cloud_run_v2_service.casework[0].name
  location = var.region
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.caseworkpush[0].email}"
}
