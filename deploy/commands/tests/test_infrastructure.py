"""Offline regression tests; fake Google Cloud and Terraform responses, no cloud writes."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("infrastructure", Path(__file__).resolve().parents[1] / "infrastructure.py")
infra = importlib.util.module_from_spec(spec)
spec.loader.exec_module(infra)

PROJECT = "documind-course-demo"
NUMBER = "123456789012"
TRUST = {"github_repository": "example/main", "github_repository_id": "12345", "deploy_ref": "refs/heads/demo"}
CONDITION = "assertion.repository_id == '12345' && assertion.repository == 'example/main' && assertion.ref == 'refs/heads/demo'"
INPUTS = {"project_id": PROJECT, "region": "asia-south1", "billing_account_id": "ABCDEF-123456-A1B2C3", **TRUST}
STATE = {"lineage": "state-lineage", "serial": 4, "resources": [{"mode": "managed", "type": "google_iam_workload_identity_pool_provider", "name": "github", "instances": [{"attributes": {"project": PROJECT, "attribute_condition": CONDITION}}]}]}
PLAN = {"format_version": "1.2", "variables": {key: {"value": value} for key, value in INPUTS.items()}, "resource_changes": []}


class FakeCommands:
    def __init__(self):
        self.calls = []
        self.state = copy.deepcopy(STATE)
        self.plan = copy.deepcopy(PLAN)
        self.plan_code = 0
        self.billing = {"projectId": PROJECT, "billingEnabled": True, "billingAccountName": "billingAccounts/ABCDEF-123456-A1B2C3"}
        self.probe_code = 1
        self.probe_error = "NOT_FOUND: workload identity provider not found"
        self.state_error = None
        self.empty_state = False
        self.billing_error = None

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs))
        code, stderr, output = 0, "", {}
        if command[:3] == ["terraform", "workspace", "show"]:
            return subprocess.CompletedProcess(command, 0, "default\n", "")
        if command[:3] == ["terraform", "state", "pull"]:
            if self.state_error:
                return subprocess.CompletedProcess(command, 1, "", self.state_error)
            if self.empty_state:
                return subprocess.CompletedProcess(command, 0, "", "")
            output = self.state
        elif command[:3] == ["gcloud", "projects", "describe"]:
            output = {"projectId": PROJECT, "projectNumber": NUMBER, "lifecycleState": "ACTIVE"}
        elif command[:4] == ["gcloud", "billing", "projects", "describe"]:
            if self.billing_error:
                return subprocess.CompletedProcess(command, 1, "", self.billing_error)
            output = self.billing
        elif command[:3] == ["gcloud", "iam", "workload-identity-pools"]:
            code, stderr = self.probe_code, self.probe_error
        elif command[:2] == ["terraform", "plan"]:
            code = self.plan_code
            for argument in command:
                if argument.startswith("-out="):
                    Path(argument[5:]).write_bytes(b"a-fake-saved-plan")
        elif command[:3] == ["terraform", "show", "-json"]:
            output = self.plan
        elif command[:2] != ["terraform", "apply"]:
            raise AssertionError(f"Unexpected command: {command}")
        return subprocess.CompletedProcess(command, code, json.dumps(output), stderr)


class InfrastructureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / ".terraform").mkdir()
        infra.write_json(self.root / ".terraform/terraform.tfstate", {"backend": {"type": "gcs", "config": {"bucket": "test-tfstate", "prefix": "documind/env"}}})
        self.env = patch.dict(os.environ, {}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.fake = FakeCommands()

    def instance(self, action="prepare", extra=()):
        args = infra.arguments([action, "--project", PROJECT, "--region", "asia-south1", "--terraform-dir", str(self.root), *extra])
        return infra.Infrastructure(args, run=self.fake)

    def test_existing_trust_wins_over_saved_download_repository(self):
        infra.write_json(self.root / infra.INPUT_FILE, {"project_id": PROJECT, "budget_amount": "500", "github_repository": "example/learners", "github_repository_id": "99999", "deploy_ref": "refs/heads/other"})
        self.instance().prepare()
        saved = infra.read_json(self.root / infra.INPUT_FILE)
        self.assertEqual(saved, {**INPUTS, "budget_amount": "500"})
        self.assertEqual((self.root / infra.INPUT_FILE).stat().st_mode & 0o777, 0o600)
        self.assertFalse(any(cmd[:3] == ["gcloud", "iam", "workload-identity-pools"] for cmd, _ in self.fake.calls))

    def test_empty_billing_environment_cannot_override_confirmed_file(self):
        os.environ["TF_VAR_billing_account_id"] = ""
        self.instance("plan").plan()
        command = next(cmd for cmd, _ in self.fake.calls if cmd[:2] == ["terraform", "plan"])
        self.assertIn(f"-var-file={self.root / infra.INPUT_FILE}", command)
        self.assertEqual(infra.read_json(self.root / infra.INPUT_FILE)["billing_account_id"], INPUTS["billing_account_id"])
        self.assertTrue((self.root / infra.SELECTED_FILE).is_file())

    def test_invalid_billing_stops_before_writing(self):
        for value in ("", "000000-000000-000000", "not-an-account"):
            with self.subTest(value=value):
                self.fake.billing["billingAccountName"] = value
                with self.assertRaises(infra.Stop):
                    self.instance().prepare()
                self.assertFalse((self.root / infra.INPUT_FILE).exists())

    def test_disabled_billing_and_wrong_project_stop(self):
        self.fake.billing["billingEnabled"] = False
        with self.assertRaises(infra.Stop):
            self.instance().prepare()
        self.fake.billing["billingEnabled"] = True
        self.fake.billing["projectId"] = "another-project"
        with self.assertRaises(infra.Stop):
            self.instance().prepare()

    def test_billing_permission_error_is_not_absence(self):
        self.fake.billing_error = "PERMISSION_DENIED: billing lookup denied"
        with self.assertRaisesRegex(infra.Stop, "PERMISSION_DENIED"):
            self.instance().prepare()

    def test_successful_empty_state_is_new_backend(self):
        self.fake.empty_state = True
        flags = ["--github-repository", TRUST["github_repository"], "--github-repository-id", TRUST["github_repository_id"], "--deploy-ref", TRUST["deploy_ref"]]
        self.instance(extra=flags).prepare()
        self.assertEqual(infra.read_json(self.root / infra.INPUT_FILE), INPUTS)

    def test_state_permission_error_is_not_new_deployment(self):
        self.fake.state_error = "403 access denied"
        with self.assertRaisesRegex(infra.Stop, "Cannot read Terraform state"):
            self.instance().prepare()
        self.assertFalse(any(cmd[:1] == ["gcloud"] for cmd, _ in self.fake.calls))

    def test_wif_permission_error_is_not_absence(self):
        self.fake.state = {"resources": []}
        self.fake.probe_error = "PERMISSION_DENIED: cannot access provider (or it may not exist)"
        with self.assertRaisesRegex(infra.Stop, "Cannot establish that WIF is absent"):
            self.instance().prepare()

    def test_existing_unmanaged_cloud_provider_requires_state_review(self):
        self.fake.state = {"resources": []}
        self.fake.probe_code = 0
        with self.assertRaisesRegex(infra.Stop, "absent from this state"):
            self.instance().prepare()

    def test_new_deployment_persists_explicit_ci_for_next_run(self):
        self.fake.state = {"resources": []}
        flags = ["--github-repository", TRUST["github_repository"], "--github-repository-id", TRUST["github_repository_id"], "--deploy-ref", TRUST["deploy_ref"]]
        self.instance(extra=flags).prepare()
        self.instance("plan").plan()
        self.assertEqual(infra.read_json(self.root / infra.INPUT_FILE), INPUTS)

    def test_existing_trust_cannot_be_switched_by_flags(self):
        with self.assertRaisesRegex(infra.Stop, "differ from existing WIF trust"):
            self.instance(extra=["--github-repository", "example/learners"]).prepare()

    def test_plan_blocks_datastore_replacement(self):
        self.fake.plan["resource_changes"] = [{"address": 'google_discovery_engine_data_store.tenant["acme"]', "type": "google_discovery_engine_data_store", "change": {"actions": ["delete", "create"]}}]
        with self.assertRaisesRegex(infra.Stop, "delete/replacement") as stopped:
            self.instance("plan").plan()
        self.assertFalse((self.root / infra.SELECTED_FILE).exists())
        for switch in ("DESK_JOB", "RECONCILE_JOB", "BATCH_JOB", "DESK_ROUTER_ALERTS", "DESK_GATE_ALERTS", "GCHAT_DOOR"):
            self.assertIn(switch, str(stopped.exception))     # the refusal names every switch a lane must keep passing

    def test_no_terraform_resource_carries_prevent_destroy(self):
        """No resource needs prevent_destroy: inspect_plan refuses every delete on make plan and make up (the test above).
        prevent_destroy refused more: Terraform rejects a whole destroy that includes one such resource, so make down
        removed nothing once the services and the corpora were gone (8 October 2026, managed.tf's data stores)."""
        root = Path(__file__).resolve().parents[2] / "terraform"
        files = sorted(p for p in root.rglob("*.tf") if ".terraform" not in p.parts)
        self.assertTrue(files, root)
        guarded = [f"{p.relative_to(root).as_posix()}:{number}" for p in files
                   for number, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
                   if re.match(r"\s*prevent_destroy\s*=", line)]
        self.assertEqual(guarded, [], "prevent_destroy makes Terraform refuse make down's whole destroy")

    def test_failed_plan_clears_old_selection(self):
        infra.write_json(self.root / infra.SELECTED_FILE, {"plan": "old.tfplan"})
        self.fake.plan_code = 1
        with self.assertRaises(infra.Stop):
            self.instance("plan").plan()
        self.assertFalse((self.root / infra.SELECTED_FILE).exists())
        self.assertFalse(list(self.root.glob("*.checked.json")))

    def test_plan_blocks_existing_wif_condition_change(self):
        self.fake.plan["resource_changes"] = [{"address": infra.WIF_ADDRESS, "type": "google_iam_workload_identity_pool_provider", "change": {"actions": ["update"], "before": {"attribute_condition": CONDITION}, "after": {"attribute_condition": CONDITION.replace("12345", "99999")}}}]
        with self.assertRaisesRegex(infra.Stop, "WIF trust change"):
            self.instance("plan").plan()

    def test_check_refuses_stale_state_without_apply(self):
        self.instance("plan").plan()
        self.fake.state["serial"] += 1
        with self.assertRaisesRegex(infra.Stop, "stale"):
            self.instance("check").check()
        self.assertFalse(any(cmd[:2] == ["terraform", "apply"] for cmd, _ in self.fake.calls))

    def test_check_refuses_changed_plan_bytes(self):
        self.instance("plan").plan()
        selected = infra.read_json(self.root / infra.SELECTED_FILE)
        Path(selected["plan"]).write_bytes(b"changed")
        with self.assertRaisesRegex(infra.Stop, "missing or changed"):
            self.instance("check").check()

    def test_check_and_exact_apply(self):
        self.instance("plan").plan()
        saved = infra.read_json(self.root / infra.SELECTED_FILE)
        self.instance("apply").apply()
        command = next(cmd for cmd, _ in self.fake.calls if cmd[:2] == ["terraform", "apply"])
        self.assertEqual(command[-1], saved["plan"])
        self.assertNotIn("-auto-approve", command)
        self.assertFalse((self.root / infra.SELECTED_FILE).exists())

    def test_critical_plan_vars_rejected(self):
        with self.assertRaisesRegex(infra.Stop, "noncritical"):
            self.instance("plan", ["--var", "project_id=another-project"]).plan()

    def test_unknown_wif_policy_cannot_be_simplified(self):
        with self.assertRaisesRegex(infra.Stop, "three-gate policy"):
            infra.parse_trust(CONDITION + " && assertion.actor == 'alice'")


class SubscriptionsNeverExpire(unittest.TestCase):
    """Every Pub/Sub subscription the kit declares holds expiration_policy { ttl = "" } (13 October 2026). Left to the
    default, Google deletes a subscription after 31 days without subscriber activity: a lane with no upload for a month
    lost documind-ingest-push and ingest-dlq-sub, and the next upload published to a topic nobody read."""

    TERRAFORM = Path(__file__).resolve().parents[2] / "terraform"

    def subscriptions(self) -> dict:
        out = {}
        for tf in sorted(self.TERRAFORM.glob("*.tf")):
            text = tf.read_text(encoding="utf-8")
            for m in re.finditer(r'^resource "google_pubsub_subscription" "(\w+)" \{\n(.*?)^\}', text, re.M | re.S):
                out[f"{tf.name}:{m.group(1)}"] = m.group(2)
        return out

    def test_every_subscription_holds_the_policy(self):
        subs = self.subscriptions()
        self.assertLessEqual({"eventarc.tf:ingest_push", "eventarc.tf:ingest_dlq_sub", "gchat.tf:gchat_push"}, set(subs))
        for name, body in subs.items():
            self.assertRegex(body, r'(?m)^  expiration_policy \{\n    ttl = ""\n  \}$', name)


class IngestBacklogAlert(unittest.TestCase):
    """The main ingest subscription's backlog pages (13 October 2026, lesson 8.4's review). dlq_depth read the dead
    letters and no policy read documind-ingest-push, so a worker that stopped answering showed only when messages
    reached the DLQ after their twelfth attempt, about an hour in. ingest_backlog reads the subscription's oldest
    unacknowledged message, on every lane, and its threshold clears one document's slowest honest turn."""

    TERRAFORM = Path(__file__).resolve().parents[2] / "terraform"
    INGEST = Path(__file__).resolve().parents[2] / "services" / "ingest"

    def block(self, kind: str, name: str, text: str) -> str:
        m = re.search(rf'^resource "{kind}" "{name}" \{{\n(.*?)^\}}', text, re.M | re.S)
        self.assertIsNotNone(m, name)
        return m.group(1)

    def policy(self) -> str:
        return self.block("google_monitoring_alert_policy", "ingest_backlog",
                          (self.TERRAFORM / "alerts.tf").read_text(encoding="utf-8"))

    def test_the_push_subscription_has_a_backlog_policy(self):
        body = self.policy()
        self.assertIn(r'resource.labels.subscription_id=\"${google_pubsub_subscription.ingest_push.name}\"', body)
        self.assertIn(r'metric.type=\"pubsub.googleapis.com/subscription/oldest_unacked_message_age\"', body)
        self.assertRegex(body, r'(?m)^      comparison      = "COMPARISON_GT"$')
        self.assertIn("notification_channels = local.alert_channel_ids", body)
        self.assertNotRegex(body, r"(?m)^  count\s*=")                  # declared on every lane, as dlq_depth is
        self.assertRegex(body, r'\n  documentation \{\n    content\s*=\s*"[^"\n]*documind-ingest-push')

    def test_the_threshold_clears_one_documents_slowest_turn(self):
        # The slowest honest turn of one message: its holder cut off just after claiming, every delivery inside the
        # claim's lease nacked, the delivery that retakes it at most one maximum backoff after the lease runs out,
        # and then one attempt of up to an ack deadline. Threshold plus duration must outlast it, or one document
        # would page as a backlog.
        body = self.policy()
        threshold = int(re.search(r"(?m)^      threshold_value = (\d+)$", body).group(1))
        duration = int(re.search(r'(?m)^      duration        = "(\d+)s"$', body).group(1))
        sub = self.block("google_pubsub_subscription", "ingest_push",
                         (self.TERRAFORM / "eventarc.tf").read_text(encoding="utf-8"))
        ack = int(re.search(r"(?m)^  ack_deadline_seconds = (\d+)$", sub).group(1))
        backoff = int(re.search(r'(?m)^    maximum_backoff = "(\d+)s"$', sub).group(1))
        lease = sum(int(n) for n in re.search(r"(?m)^LEASE_SECONDS = ([\d +]+)$", (
            self.INGEST / "idempotency.py").read_text(encoding="utf-8")).group(1).split("+"))
        self.assertGreater(lease, ack, "a claim's lease outlasts the deadline its request is cut at")
        self.assertGreater(threshold + duration, lease + backoff + ack)
        self.assertLess(threshold, 3600, "the backlog pages before the dead-letter queue would, about an hour in")


class LaneSwitchesAreKept(unittest.TestCase):
    """11 December 2026: what an apply was made with is kept for the next plan (terraform/lane-switches.mk)."""

    @staticmethod
    def plan(**values):
        return {"variables": {key: {"value": value} for key, value in values.items()}}

    def test_only_the_switches_that_are_on_with_the_case_rooms_image(self):
        plan = self.plan(batch_job=True, casework=True, casework_image="r/casework:abc", desk_job=False,
                         reconcile_job="false")
        self.assertEqual(infra.lane_switches(plan),
                         {"BATCH_JOB": "true", "CASEWORK": "true", "CASEWORK_IMAGE": "r/casework:abc"})
        self.assertEqual(infra.lane_switches(self.plan(casework=False, casework_image="r/casework:abc")), {})

    def test_every_guarded_switch_has_a_terraform_name(self):
        self.assertEqual(set(infra.SWITCH_VARS), set(infra.SWITCHES))

    def test_the_file_is_written_then_removed_when_nothing_is_on(self):
        with tempfile.TemporaryDirectory() as directory:
            path = infra.write_switches(directory, {"CASEWORK": "true", "BATCH_JOB": "true"})
            lines = path.read_text().splitlines()
            self.assertEqual([line for line in lines if "=" in line and not line.startswith("#")],
                             ["BATCH_JOB = true", "CASEWORK = true"])
            infra.write_switches(directory, {})
            self.assertFalse(path.exists())

    def test_make_reads_it_last_and_git_ignores_it(self):
        kit = Path(__file__).resolve().parents[2]
        self.assertTrue((kit / "mk" / "lane.mk").read_text().rstrip().endswith("-include $(TF_DIR)/lane-switches.mk"))
        self.assertIn("terraform/lane-switches.mk", (kit / ".gitignore").read_text().splitlines())

    def test_a_refused_delete_names_the_switches_and_the_admin_list(self):
        # 11 December 2026: a plan made with an empty ADMIN_EMAILS deletes the alert channel, and the refusal used to
        # blame the switches alone.
        expected = {key: "x" for key in infra.CRITICAL}
        plan = {"variables": {key: {"value": "x"} for key in infra.CRITICAL},
                "resource_changes": [{"address": "google_monitoring_notification_channel.email[\"a@b.example\"]",
                                      "type": "google_monitoring_notification_channel",
                                      "change": {"actions": ["delete"], "before": {}, "after": None}}]}
        with self.assertRaises(infra.Stop) as stop:
            infra.inspect_plan(plan, expected)
        text = str(stop.exception)
        self.assertIn("google_monitoring_notification_channel.email", text)
        for needle in ("BATCH_JOB", "CASEWORK", "ADMIN_EMAILS may not be the list of the last apply"):
            self.assertIn(needle, text)

    def test_the_lanes_model_is_kept_when_it_is_not_the_kits_own(self):
        # A project that cannot call gemini-3.6-flash names its model once, on make plan; the kit's own is not written.
        self.assertEqual(infra.lane_switches(self.plan(lane_model="gemini-3.1-flash-lite")),
                         {"LANE_MODEL": "gemini-3.1-flash-lite"})
        self.assertEqual(infra.lane_switches(self.plan(lane_model="gemini-3.6-flash", batch_job=True)),
                         {"BATCH_JOB": "true"})
        self.assertEqual(infra.lane_switches(self.plan(batch_job=True)), {"BATCH_JOB": "true"})   # a plan before the variable
        with tempfile.TemporaryDirectory() as directory:
            path = infra.write_switches(directory, {"LANE_MODEL": "gemini-3.1-flash-lite"})
            self.assertIn("LANE_MODEL = gemini-3.1-flash-lite", path.read_text().splitlines())

    def test_the_case_rooms_model_is_kept_only_when_given_apart_from_the_lanes(self):
        on = dict(casework=True, casework_image="r/casework:abc")
        same = self.plan(lane_model="gemini-3.1-flash-lite", casework_model="gemini-3.1-flash-lite", **on)
        self.assertEqual(infra.lane_switches(same), {"LANE_MODEL": "gemini-3.1-flash-lite", "CASEWORK": "true",
                                                     "CASEWORK_IMAGE": "r/casework:abc"})
        apart = self.plan(lane_model="gemini-3.1-flash-lite", casework_model="gemini-3.1-pro-preview", **on)
        self.assertEqual(infra.lane_switches(apart)["CASEWORK_MODEL"], "gemini-3.1-pro-preview")
        default = self.plan(casework_model="gemini-3.6-flash", **on)                # neither named: nothing more to keep
        self.assertEqual(infra.lane_switches(default), {"CASEWORK": "true", "CASEWORK_IMAGE": "r/casework:abc"})
        off = self.plan(lane_model="gemini-3.1-flash-lite", casework=False, casework_model="gemini-3.1-pro-preview")
        self.assertEqual(infra.lane_switches(off), {"LANE_MODEL": "gemini-3.1-flash-lite"})

    def test_every_service_is_deployed_with_the_lanes_model(self):
        # One name, LANE_MODEL in mk/lane.mk: the API's two settings and the Case Room's follow it in make, the plan
        # carries it, and deploy-services hands it to each DEPLOY block that starts a service which calls a model.
        kit = Path(__file__).resolve().parents[2]
        read = lambda *parts: kit.joinpath(*parts).read_text(encoding="utf-8")      # noqa: E731
        lane, makefile = read("mk", "lane.mk"), read("Makefile")
        self.assertIn("\nLANE_MODEL ?= gemini-3.6-flash\nTF_EXTRA_VARS += -var lane_model=$(LANE_MODEL)\n", lane)
        self.assertLess(lane.index("\nLANE_MODEL ?="), lane.index("-include $(TF_DIR)/lane-switches.mk"))
        for name in ("GENERATOR_MODEL", "RAG_MODEL_BASE", "CASEWORK_MODEL"):          # a default a makefile set, not one given
            self.assertIn(f"\nifeq ($(origin {name}),file)\n{name} = $(LANE_MODEL)\nendif\n", lane)
        self.assertIn("\nGENERATOR_MODEL ?= gemini-3.6-flash\nRAG_MODEL_BASE  ?= gemini-3.6-flash\n", makefile)
        self.assertIn("\t  LANE_MODEL=$(LANE_MODEL) GENERATOR_MODEL=$(GENERATOR_MODEL) ", makefile)
        self.assertIn(" LANE_MODEL=$(LANE_MODEL) sh smoke/preflight.sh\n", makefile)
        self.assertIn("\nCASEWORK_MODEL ?= gemini-3.6-flash\n", read("mk", "casework.mk"))
        self.assertRegex(read("terraform", "variables.tf"),
                         r'variable "lane_model" \{\n  type += string\n  default += "gemini-3\.6-flash"\n')
        self.assertEqual(infra.LANE_MODEL, ("LANE_MODEL", "lane_model", "gemini-3.6-flash"))
        for script, names in (("lesson-12.5.sh", ("GEN_MODEL",)), ("lesson-12.8.sh", ("CHAT_MODEL", "DESK_AGENT_MODEL")),
                              ("lesson-8.4.sh", ("AGENT_MODEL",)), ("lesson-12.4.sh", ("RAG_MODEL",))):
            env = next(line for line in read("commands", script).splitlines() if line.lstrip().startswith("--set-env-vars="))
            for name in names:
                self.assertIn(f"|{name}=${{LANE_MODEL:-gemini-3.6-flash}}", env, script)
        api = read("commands", "lesson-12.2.sh")
        self.assertIn("|GENERATOR_MODEL=${GENERATOR_MODEL-gemini-3.6-flash}|RAG_MODEL_BASE=${RAG_MODEL_BASE-gemini-3.6-flash}|", api)
        preflight = read("smoke", "preflight.sh")
        self.assertIn('MODEL="${LANE_MODEL:-gemini-3.6-flash}"', preflight)
        self.assertIn('answers) ok "model $MODEL answers on this project" ;;', preflight)
        self.assertIn("export LANE_MODEL=gemini-3.1-flash-lite", preflight)


if __name__ == "__main__":
    unittest.main()
