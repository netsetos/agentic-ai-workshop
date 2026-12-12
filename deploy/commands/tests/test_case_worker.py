"""The Case Room's board, kept, and its casework worker (the Case Room report's Phases 2 and 3): commands/case_board.py,
services/casework/ and terraform/casework.tf.

    python -m unittest commands/tests/test_case_worker.py -v         # from deploy/

The first half needs the standard library only and runs in CI's shared interpreter: the board's thread (a hash of the
tenant and the case, never their names); the casework switch; the push envelope; the lease (taken, busy, taken over
once it expires, renewed and let go only by its holder, done); and the worker on a stand-in board and a stand-in
Firestore (services/casework/store.py): a duplicate delivery skipped, an expired lease taken over, a drain (asked for
at rest and mid-run, by the switch, at the open), a delivery out of time answering 503 and the next going on, shadow's
no hand-over, an idempotent hand-over, the projection written into the tenant's own queue record and no other, a case
file of another tenant never run, an unread switch, failures acknowledged after five, the budget across deliveries,
rag-api woken before a live run that may send scouts and never otherwise (shared/documind_tools.wake(): one GET
/health, a failure as data); the payroll case's fields; casework.tf's resources behind var.casework and their grants;
the image's build files.

The second half runs the Case Room's graph itself on the scripted model over the kit's corpus, with the chat image's
pins and the local lane's langgraph-checkpoint-sqlite (services/chat/requirements-local.txt): the saver for each kind of
URL; a case run to the payroll approver's pause by one graph and resumed by a fresh graph in a second process on the
same SQLite file; the worker carrying the baseline case from open to a hand-over written once, in shadow, through the
switch turned off mid-run, a drain asked for mid-run and a delivery out of time; and the app's route. Without the pins
it is skipped and says so; with DOCUMIND_REQUIRE_LIBS=1 a missing pin is an error.

No test calls a model or a cloud API.
"""
from __future__ import annotations

import ast
import base64
import copy
import hashlib
import importlib.util
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import unittest
import warnings
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[2]
for _p in (str(KIT / "services" / "casework"), str(KIT / "commands"), str(KIT / "services" / "chat"), str(KIT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import case_board  # noqa: E402 - the standard library at import
import case_room as cr  # noqa: E402
import leases  # noqa: E402
import store  # noqa: E402
import worker  # noqa: E402
from shared import cases, documind_tools, ff_case  # noqa: E402


def _found(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except ModuleNotFoundError:
        return False


FRAMEWORKS = all(_found(m) for m in ("langchain", "langgraph", "langchain_google_genai", "langgraph.checkpoint.sqlite",
                                     "fastapi", "httpx"))
REQUIRE = os.environ.get("DOCUMIND_REQUIRE_LIBS") == "1"
PINS = ("needs the chat image's pins and langgraph-checkpoint-sqlite: pip install -r services/chat/requirements.txt "
        "langgraph-checkpoint-sqlite==3.1.1")
BASE = cr.case_by_id("ff-acme-e3-baseline")
CASE = "5f1c0e7a9b3d4c2e8a6f0b1d3c5e7a9b"           # a queue case id: 32 hex digits, as shared/cases.py makes them
PROJECT = "documind-ai-YOUR-ID"
SUB = f"projects/{PROJECT}/subscriptions/{worker.SUBSCRIPTION}"
T0 = datetime(2026, 12, 7, 5, 0, tzinfo=timezone.utc)


def read(*parts) -> str:
    return KIT.joinpath(*parts).read_text(encoding="utf-8")


def envelope(msg: dict, subscription: str = SUB) -> bytes:
    data = base64.b64encode(json.dumps(msg).encode()).decode()
    return json.dumps({"message": {"data": data, "messageId": "1"}, "subscription": subscription}).encode()


def the_case(case_id: str = CASE, tenant: str = "acme") -> dict:
    """The baseline case as a case file in production: the queue's id, its own tenant, and no seat answered yet."""
    return {**copy.deepcopy(BASE), "id": case_id, "tenant": tenant, "seats": {"sign_off": []}}


# ================================================================== DocuMind's own interface, against the worker
def _local_transactional(fn):
    """google.cloud.firestore.transactional, over the stand-in store's transaction (store.py's commit_once)."""
    def run(tx, *args, **kwargs):
        return tx.commit_once(lambda t: fn(t, *args, **kwargs))
    return run


LOCAL_FS = type("LocalFirestore", (), {"transactional": staticmethod(_local_transactional), "DELETE_FIELD": None})
ON = {"casework": "on"}
PAY1, PAY2, GRC = "payroll1@acme.example", "payroll2@acme.example", "grc1@acme.example"


class Topic:
    """The casework topic as services/chat/casework_desk.py publishes to it, and Pub/Sub's push of what it holds."""

    def __init__(self):
        self.data = []

    def post(self, url, json=None, timeout=None):
        self.data.append(json["messages"][0]["data"])
        return type("Resp", (), {"status_code": 200, "json": lambda self: {"messageIds": ["1"]}})()

    def push(self, deps) -> tuple[int, dict]:
        """The last message, pushed to the worker as Pub/Sub pushes it, read by the worker's own parser."""
        env = {"message": {"data": self.data[-1], "messageId": str(len(self.data))}, "subscription": SUB}
        return worker.handle(json.dumps(env).encode(), deps, PROJECT)


def desk_case(db, case_id: str = CASE) -> None:
    """A leaver's exit-dues case in the payroll queue, raised and sent from the Desk (shared/cases.py's fields)."""
    db.collection(worker.QUEUE).document(case_id).set({
        "case_id": case_id, "tenant": "acme", "requester": "leaver@acme.example", "case_type": "exit_dues",
        "queue": "payroll", "status": "open", "source": "button", "via": "direct", "created_at": T0, "opened_at": T0,
        "summary": "My last working day was 4 December.", "last_working_day": "2026-12-04", "audit_pending": []})


# ================================================================== a stand-in board
class FakeTreasurer:
    def __init__(self):
        self.calls, self.inr, self.granted = 0, 0.0, {"calls": 0.0, "inr": 0.0, "seconds": 0.0}

    def step(self):
        self.calls += 1
        self.inr += 0.5
        for k, v in (("calls", 4), ("inr", 2.0), ("seconds", 50.0)):
            self.granted[k] += v

    def spent(self) -> dict:
        return {"calls": self.calls, "inr": self.inr, "rag_inr": 0.0, "granted": dict(self.granted)}


class FakeBoard:
    """case_board.Board's contract on a scripted case: open_case, lead, scout, reckon and compose, each a step, then the
    payroll approver's pause; a resume runs sign_off (four eyes: the opener's own answer is refused and the pause
    stays) and hand_over. Each step's end calls on_step, and a reason it returns stops the run before the next step,
    as Board.run() drains. during(node), when set, runs at each step's end first: a message, a switch or the clock
    moving while a delivery runs. plan_review: the lead's plan departs, so the initiator's seat waits after the lead's
    step (only the opener's approval passes it); ruling: a contested point waits for the legal reviewer after the
    hand-over, as the graph's legal seat does. A case lacking a fact its lines need ends needs_fact at the reckoner,
    and a supply goes on from there with the case the worker hands it. Every decision names its seat, as
    case_room.seat_record() writes it."""
    STEPS = ("open_case", "lead", "scout", "reckon", "compose")
    SIGN_OFF = {"seat": "payroll_approver", "asks": "the statement, for a second payroll person's sign-off",
                "decisions": ["approve", "reject"], "due_by": "2026-12-08",
                "statement": "Full and final settlement statement.", "findings": [], "points": [],
                "blocking": [], "tracks": {"pay_now": ["leave_encashed", "wages_due"], "dispute": []}}

    def __init__(self):
        self.boards, self.runs, self.contexts, self.fail, self.during = {}, [], [], 0, None
        self.records = True                       # False: a resume that writes no decision (a seat built otherwise)
        self.plan_review = self.ruling = False
        self.live = False                         # True: a live board, whose runs may search rag-api

    def state(self, tenant: str, case_id: str) -> dict:
        b = self.boards.get((tenant, case_id))
        if b is None:
            return {"values": {}, "next": [], "waiting": []}
        return copy.deepcopy({"values": b["values"], "next": b["next"], "waiting": b["waiting"]})

    def context(self, case: dict, granted=None, **extra) -> dict:
        ctx = {"llm": None, "treasurer": FakeTreasurer(), "calls": [], "granted_before": dict(granted or {}),
               "live": self.live, **extra}
        self.contexts.append(ctx)
        return ctx

    def _apply(self, case: dict, b: dict, node: str, ctx: dict) -> None:
        v = b["values"]
        plan = v.get("plan") or {}
        if node == "open_case":
            v.update(status="open", facts=case["facts"])
        elif node == "lead":
            v["plan"] = cr.template_plan(case)
            ctx["treasurer"].step()
        elif node == "scout":
            v["evidence"] = [{"claim": f, "quote": "q", "passage": {"chunk_id": f}}
                             for s in plan["steps"] if s["step"] == "scout" for f in s["find"]]
            ctx["treasurer"].step()
        elif node == "reckon":
            if ff_case.missing_facts(case["facts"]):    # a fact missing: the board ends here and waits for it
                v.update(status="needs_fact", stop="a fact the case lacks: the initiator is asked")
                b["next"] = []
                return
            lines = next(s["lines"] for s in plan["steps"] if s["step"] == "reckon")
            v["derivations"] = [{"line": ln} for ln in lines]
            ctx["treasurer"].step()
        elif node == "compose":
            v.update(clocks=[{"clock": "wages_due"}, {"clock": "gratuity_due"}], points=[], findings=[],
                     status="audited", draft={"statement": "Full and final settlement statement."})
            ctx["treasurer"].step()
        elif node == "hand_over":
            signer = next(d for d in reversed(v["decisions"]) if d["accepted"])
            record = {"case": case["id"], "tenant": case["tenant"], "queue": "payroll",
                      "statement": "Full and final settlement statement.", "pay_now": ["leave_encashed", "wages_due"],
                      "dispute": [], "clocks": [{"clock": "wages_due", "due": "2026-12-08",
                                                 "cites": "Code on Wages, 2019, s.17(2)"},
                                                {"clock": "gratuity_due", "due": "2027-01-03",
                                                 "cites": "Code on Social Security, 2020, s.56(3)"}],
                      "signed_by": signer["email"], "points": []}
            record["key"] = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()[:32]
            v.update(handover=record, status="handed_over", stop="achieved: signed by a second payroll person")
            if self.ruling:
                b["next"], b["waiting"] = ["legal"], [{"seat": "legal_reviewer", "case": case["id"],
                                                       "point": "gratuity_deemed_fifth_year",
                                                       "candidates": [{"id": "deemed"}, {"id": "five_completed"}]}]

    def run(self, case, context, how="start", value=None, on_step=None):
        self.runs.append(how)
        if self.fail:
            self.fail -= 1
            raise RuntimeError("the model is unwell")
        key = (case["tenant"], case["id"])
        if how == "start":
            self.boards[key] = {"values": {"case": case, "decisions": [], "events": []}, "next": list(self.STEPS),
                                "waiting": []}
        b = self.boards[key]
        if how == "supply":                               # the facts given: the run goes on with the case as it is
            b["values"].update(case=case, status="open", stop=None, supplied=b["values"].get("supplied", 0) + 1)
            b["next"] = ["reckon", "compose"]
        if how == "resume":
            if not self.records:
                return "ran", None
            seat = b["waiting"][0]["seat"] if b["waiting"] else None
            if seat == "legal_reviewer":                  # the ruling, after the hand-over: the case ends
                b["values"]["decisions"].append({"seat": seat, "email": value.get("email"), "accepted": True})
                b["waiting"], b["next"] = [], []
                return "ran", None
            if seat == "initiator":                       # a departing plan: the opener approves it, or nobody does
                ok = value.get("email") == case["opened_by"]["email"] and value.get("decision") == "approve"
                b["values"]["decisions"].append({"seat": seat, "email": value.get("email"), "accepted": ok,
                                                 "why": None if ok else "a departing plan is approved by the opener"})
                if not ok:
                    return "ran", None
                b["waiting"] = []
            else:
                ok = value.get("email") != case["opened_by"]["email"] and value.get("decision") == "approve"
                b["values"]["decisions"].append({"seat": "payroll_approver", "email": value.get("email"),
                                                 "accepted": ok, "why": None if ok else
                                                 "the person who opened the case cannot sign it: a second person signs"})
                if not ok:
                    return "ran", None
                b["waiting"], b["next"] = [], ["hand_over"]
                b["values"]["status"] = "approved"
        while b["next"]:
            node = b["next"].pop(0)
            self._apply(case, b, node, context)
            if not b["next"] and node == "compose":
                b["next"], b["waiting"] = ["sign_off"], [{**self.SIGN_OFF, "case": case["id"]}]
            if node == "lead" and self.plan_review and not any(d["seat"] == "initiator" and d["accepted"]
                                                               for d in b["values"]["decisions"]):
                b["waiting"] = [{"seat": "initiator", "case": case["id"], "departures": ["bench"]}]
            if self.during:
                self.during(node)
            why = on_step(copy.deepcopy(b["values"]), [node]) if on_step else None
            if why and b["next"] and not b["waiting"]:
                return "drained", why
            if b["waiting"]:
                break
        return "ran", None


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


# ================================================================== the standard-library half
class TheBoardsThread(unittest.TestCase):
    def test_the_thread_is_a_hash_of_the_tenant_and_the_case(self):
        t = case_board.thread_id("acme", CASE)
        self.assertRegex(t, r"^case:[0-9a-f]{64}$")
        self.assertEqual(t, "case:" + hashlib.sha256(json.dumps(["acme", CASE], separators=(",", ":"))
                                                     .encode()).hexdigest())
        self.assertEqual(t, case_board.thread_id("acme", CASE))                        # the same case, the same board
        self.assertNotEqual(t, case_board.thread_id("zeta", CASE))                     # another company's never
        self.assertNotEqual(t, case_board.thread_id("acme", CASE, "swarm"))            # the bench names its arm
        self.assertNotEqual(case_board.thread_id("acme", CASE, "lplus"), case_board.thread_id("acme", CASE, "swarm"))
        self.assertNotEqual(case_board.thread_id("a:b", "c"), case_board.thread_id("a", "b:c"))
        self.assertNotIn("acme", t)
        self.assertEqual(t.count(":"), 1)               # a chat thread is tenant:user:session, three parts
        self.assertEqual(case_board.config("acme", CASE), {"configurable": {"thread_id": t}, "recursion_limit": 200})
        for bad in (("", CASE), ("acme", ""), (None, CASE)):
            with self.assertRaises(ValueError):
                case_board.thread_id(*bad)

    def test_the_switch(self):
        mode = case_board.casework_mode
        for doc, want in (({"casework": "on"}, "on"), ({"casework": " Shadow "}, "shadow"),
                          ({"casework": "off"}, "off"), ({"casework": "yes"}, "off"), ({}, "off"), (None, "off"),
                          ({"desk_route": "on"}, "off")):
            with self.subTest(doc=doc):
                self.assertEqual(mode("acme", doc), want)
        self.assertEqual(mode("acme", lambda t: {"casework": "on" if t == "acme" else "off"}), "on")
        self.assertEqual(mode("zeta", lambda t: {"casework": "on" if t == "acme" else "off"}), "off")

        def unwell(tenant):
            raise RuntimeError("firestore is unwell")
        self.assertEqual(mode("acme", unwell), "off")                    # never on for want of a read
        self.assertEqual(mode("acme", unwell, unread="shadow"), "shadow")  # what the caller read last
        self.assertIsNone(mode("acme", unwell, unread=None))             # the worker's 503

    def test_the_budget_left_after_earlier_deliveries(self):
        self.assertEqual(case_board.budget_left(None), {"calls": 80.0, "inr": 40.0, "seconds": 900.0})
        self.assertEqual(case_board.budget_left({"calls": 43, "inr": 21.5, "seconds": 520.0}),
                         {"calls": 37.0, "inr": 18.5, "seconds": 380.0})
        self.assertEqual(case_board.budget_left({"calls": 99})["calls"], 0.0)          # never below nothing
        t = cr.Treasurer(case_board.budget_left({"calls": 70, "inr": 0, "seconds": 0}))
        self.assertIsNone(t.grant("case_lead"))          # 12 calls do not fit in the 10 left: the slice is refused


class ThePush(unittest.TestCase):
    def test_a_message_is_read_field_by_field(self):
        ok = {"tenant": "acme", "case_id": CASE, "action": "open"}
        self.assertEqual(worker.message_of(json.loads(envelope(ok))), ok)
        bad = [{**ok, "action": "close"}, {**ok, "tenant": "Acme"}, {**ok, "case_id": "../x"}, {**ok, "facts": {}},
               {"tenant": "acme", "case_id": CASE}, {**ok, "case_id": 7}]
        for msg in bad:
            with self.subTest(msg=msg):
                self.assertIsNone(worker.message_of(json.loads(envelope(msg))))
        listed = {"message": {"data": base64.b64encode(b"[1]").decode()}}
        for env in ({"message": {"data": "not base64!"}}, {"message": {}}, None, [], listed):
            self.assertIsNone(worker.message_of(env))

    def test_the_envelope_is_the_casework_subscriptions(self):
        deps = worker.Deps(store.LocalStore(), FakeBoard(), lambda t: {"casework": "on"})
        p = patch.object(worker.log, "warning", lambda *a: None)
        p.start()
        self.addCleanup(p.stop)
        status, row = worker.handle(envelope({"tenant": "acme", "case_id": CASE, "action": "open"},
                                             f"projects/{PROJECT}/subscriptions/documind-gchat-push"), deps, PROJECT)
        self.assertEqual((status, row["reason"]), (401, "wrong_subscription"))
        status, row = worker.handle(envelope({"tenant": "acme", "case_id": CASE, "action": "close"}), deps, PROJECT)
        self.assertEqual((status, row["outcome"]), (204, "bad_message"))   # not ours: acknowledged, never retried
        self.assertEqual(deps.board.runs, [])


class TheLease(unittest.TestCase):
    def setUp(self):
        self.db, self.t = store.LocalStore(), [T0]
        p = patch.object(leases, "_now", lambda: self.t[0])
        p.start()
        self.addCleanup(p.stop)

    def later(self, seconds):
        self.t[0] += timedelta(seconds=seconds)

    def test_one_delivery_a_case_and_a_dead_ones_lease_expires(self):
        k = case_board.case_key("acme", CASE)
        got = leases.take(k, "acme", CASE, "first", self.db)
        self.assertEqual((got["state"], got["attempts"], got["took_over"]), ("working", 1, False))
        self.assertEqual(leases.take(k, "acme", CASE, "second", self.db)["state"], "busy")
        self.later(leases.LEASE_S - 1)
        self.assertEqual(leases.take(k, "acme", CASE, "second", self.db)["state"], "busy")
        self.assertIsNotNone(leases.renew(k, "first", {"spent": {"calls": 3}}, self.db))   # the heartbeat
        self.later(leases.LEASE_S - 1)
        self.assertEqual(leases.take(k, "acme", CASE, "second", self.db)["state"], "busy")  # renewed: still alive
        self.later(2)
        got = leases.take(k, "acme", CASE, "second", self.db)                    # not renewed for LEASE_S: dead
        self.assertEqual((got["state"], got["attempts"], got["took_over"]), ("working", 2, True))
        self.assertEqual(got["record"]["spent"], {"calls": 3})                   # what the first had spent is kept
        self.assertIsNone(leases.renew(k, "first", {}, self.db))                 # the first, alive after all, lost it
        self.assertFalse(leases.release(k, "first", "idle", {}, self.db))       # and cannot let go of another's
        self.assertTrue(leases.release(k, "second", "done", {}, self.db))
        self.assertEqual(leases.take(k, "acme", CASE, "third", self.db)["state"], "done")
        doc = self.db.doc(f"{leases.COLLECTION}/{k}")
        self.assertEqual(set(doc) - {"spent"}, {"tenant", "case_id", "state", "owner", "attempts", "leased_at",
                                               "created_at"})                   # no fact, note or name
        with self.assertRaises(ValueError):
            leases.release(k, "second", "working", {}, self.db)

    def test_a_drain_marks_a_resting_case_and_reaches_a_running_one(self):
        k = case_board.case_key("acme", CASE)
        self.assertEqual(leases.drain(k, "acme", CASE, "stop", self.db), {})       # never leased: a resting lease
        self.assertEqual(self.db.doc(f"{leases.COLLECTION}/{k}")["view"]["stage"], "drained")
        leases.take(k, "acme", CASE, "first", self.db)
        self.assertEqual(leases.drain(k, "acme", CASE, "stop", self.db)["state"], "working")
        self.assertEqual(leases.renew(k, "first", {}, self.db)["drain"], "stop")  # seen at the next step


class TheWorker(unittest.TestCase):
    def setUp(self):
        self.db, self.board, self.clock, self.t = store.LocalStore(), FakeBoard(), Clock(), [T0]
        self.mode = {"acme": "on"}
        self.db.collection(worker.CASE_FILES).document(CASE).set(the_case())
        self.db.collection(worker.QUEUE).document(CASE).set({"case_id": CASE, "tenant": "acme",
                                                             "case_type": "exit_dues", "queue": "payroll"})
        for t, m in self.mode.items():
            self.db.collection(worker.SETTINGS).document(t).set({"casework": m})
        self.deps = worker.Deps(self.db, self.board, worker.Settings(self.db, ttl_s=0), self.clock)
        for p in (patch.object(leases, "_now", lambda: self.t[0]), patch.object(worker.log, "info", lambda *a: None),
                  patch.object(worker.log, "warning", lambda *a: None)):
            p.start()
            self.addCleanup(p.stop)

    # helpers
    def deliver(self, action: str, case_id: str = CASE, tenant: str = "acme"):
        return worker.handle(envelope({"tenant": tenant, "case_id": case_id, "action": action}), self.deps, PROJECT)

    def switch(self, mode: str, tenant: str = "acme"):
        self.db.collection(worker.SETTINGS).document(tenant).set({"casework": mode})

    def lease(self) -> dict:
        return self.db.doc(f"{leases.COLLECTION}/{case_board.case_key('acme', CASE)}") or {}

    def queue_view(self) -> dict:
        return (self.db.doc(f"{worker.QUEUE}/{CASE}") or {}).get("casework") or {}

    def payroll(self) -> list[dict]:
        return [d for p, d in self.db.docs.items() if p.startswith("cases/") and d.get("source") == "casework"]

    def answers(self, *emails):
        self.db.collection(worker.CASE_FILES).document(CASE).update({"seats": {"sign_off": [
            {"email": e, "roles": ["payroll"], "tenant": "acme", "decision": "approve"} for e in emails]}})

    def seat(self, name: str, *answers):
        """Answers in one seat's own list of the case file, beside the others."""
        seats = dict(self.case_file().get("seats") or {})
        self.db.collection(worker.CASE_FILES).document(CASE).update({"seats": {**seats, name: list(answers)}})

    def case_file(self) -> dict:
        return self.db.doc(f"{worker.CASE_FILES}/{CASE}") or {}

    def decisions(self) -> list[dict]:
        return self.board.state("acme", CASE)["values"].get("decisions") or []

    # the path
    def test_open_runs_to_the_seat_and_resume_hands_over_once(self):
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], row["stage"], row["calls"]), (204, "waiting", "awaiting_sign_off", 4))
        self.assertEqual(self.board.runs, ["start"])
        view = self.queue_view()
        self.assertEqual((view["stage"], view["mode"]), ("awaiting_sign_off", "on"))
        self.assertEqual(view["progress"], {"finds": [4, 4], "lines": [6, 6], "clocks": 2, "points": 0, "findings": 0,
                                            "decisions": 0, "refused_writes": 0})
        self.assertEqual(view["cost"], {"calls": 4, "inr": 2.0, "rag_inr": 0.0})
        self.assertEqual((self.lease()["state"], self.lease()["attempts"]), ("idle", 1))
        self.answers("payroll2@acme.example")
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over", "handed_over"))
        [pay] = self.payroll()
        self.assertEqual((pay["queue"], pay["case_type"], pay["status"]), ("payroll", "exit_dues", "open"))
        self.assertEqual(self.queue_view()["handover"], {"key": pay["case_id"], "written": True})
        self.assertEqual(self.lease()["state"], "done")
        self.assertEqual(set(row), {"event", "tenant", "case", "action", "outcome", "stage", "mode", "attempts",
                                    "calls", "inr", "latency_ms"})          # no fact, note, figure or name

    def test_the_case_view_shows_the_progress_and_the_settlement(self):
        self.deliver("open")
        view = cases.view(self.db.doc(f"{worker.QUEUE}/{CASE}"))         # GET /v1/cases/{id}, as the opener reads it
        cw = view["casework"]
        self.assertEqual((cw["stage"], cw["progress"]["lines"]), ("awaiting_sign_off", [6, 6]))
        self.assertEqual(cw["updated_at"], T0.isoformat())                # a date inside the view, as text
        self.assertIn(cw["stage"], worker.STAGES)
        self.answers("payroll2@acme.example")
        self.deliver("resume")
        [pay] = self.payroll()
        shown = cases.view(pay)                                           # the payroll queue's own read of it
        self.assertEqual((shown["source"], shown["settlement"]["signed_by"]), ("casework", "payroll2@acme.example"))
        self.assertIn(shown["source"], cases.SOURCES)
        self.assertEqual(cases.view(self.db.doc(f"{worker.QUEUE}/{CASE}"))["casework"]["handover"],
                         {"key": pay["case_id"], "written": True})

    def test_a_duplicate_delivery_is_skipped(self):
        self.deliver("open")
        status, row = self.deliver("open")                       # the same message again: the case waits at its seat
        self.assertEqual((status, row["outcome"], self.board.runs), (204, "skipped", ["start"]))
        self.assertEqual(self.deliver("resume")[1]["outcome"], "waiting")      # nobody has answered the seat yet
        self.assertEqual(self.board.runs, ["start"])
        # Two deliveries at once: the second meets the first's lease, runs nothing, and Pub/Sub delivers it again.
        self.answers("payroll2@acme.example")
        first = {}

        def second_arrives(node):
            if not first:
                first["got"] = self.deliver("resume")
        self.board.during = second_arrives
        status, row = self.deliver("resume")
        self.assertEqual((first["got"][0], first["got"][1]["outcome"]), (503, "busy"))
        self.assertEqual((status, row["outcome"]), (204, "handed_over"))
        self.board.during = None
        runs = list(self.board.runs)
        status, row = self.deliver("resume")                     # delivered again after the hand-over
        self.assertEqual((status, row["outcome"], self.board.runs), (204, "done", runs))
        self.assertEqual(len(self.payroll()), 1)

    def test_an_expired_lease_is_taken_over(self):
        # A worker that died mid-run: its lease working, its board stopped after the lead's step.
        key = case_board.case_key("acme", CASE)
        leases.take(key, "acme", CASE, "dead", self.db)
        self.board.run(the_case(), self.board.context(the_case()), "start",
                       on_step=lambda values, nodes: "the process died" if nodes == ["lead"] else None)
        self.assertEqual(self.board.state("acme", CASE)["next"], ["scout", "reckon", "compose"])
        status, row = self.deliver("open")                       # Pub/Sub delivers it again: the lease is still fresh
        self.assertEqual((status, row["outcome"]), (503, "busy"))
        self.t[0] += timedelta(seconds=leases.LEASE_S + 1)
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], row["attempts"]), (204, "waiting", 2))
        self.assertEqual(self.board.runs[-1], "continue")       # from the dead worker's last step, not the start
        self.assertEqual(self.queue_view()["stage"], "awaiting_sign_off")
        self.assertIsNone(leases.renew(key, "dead", {}, self.db))

    def test_a_drain_at_rest_and_mid_run(self):
        self.deliver("open")
        status, row = self.deliver("drain")                      # at rest: the case says so, and stays there
        self.assertEqual((status, row["outcome"]), (204, "drained"))
        self.assertEqual((self.queue_view()["stage"], self.queue_view()["stop"]), ("drained", worker.ASKED))
        self.assertEqual(self.deliver("open")[1]["outcome"], "drained")
        self.answers("payroll2@acme.example")
        self.assertEqual(self.deliver("resume")[1]["outcome"], "handed_over")    # a resume clears it and goes on
        self.assertIsNone(self.lease().get("drain"))

        # Mid-run: a drain message arrives while a delivery runs another case.
        other = "6a2d1f8b0c4e5d3f9b7a1c2e4d6f8a0b"
        self.db.collection(worker.CASE_FILES).document(other).set(the_case(other))
        asked = {}

        def drain_arrives(node):
            if node == "lead" and not asked:
                asked["row"] = self.deliver("drain", other)
        self.board.during = drain_arrives
        status, row = self.deliver("open", other)
        self.assertEqual(asked["row"][1]["outcome"], "drain_asked")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "drained", "drained"))
        self.assertEqual(self.board.state("acme", other)["next"], ["scout", "reckon", "compose"])  # stopped there
        self.board.during = None
        self.assertEqual(self.deliver("resume", other)[1]["outcome"], "waiting")    # resumed: on to the seat

    def test_the_switch_refuses_a_new_case_and_drains_an_open_one(self):
        self.switch("off")
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], row["stage"], self.board.runs),
                         (204, "refused_off", "switched_off", []))
        self.switch("on")

        def turned_off(node):
            if node == "scout":
                self.switch("off")
        self.board.during = turned_off
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"]), (204, "drained"))
        self.assertEqual(self.queue_view()["stop"], worker.OFF)
        self.assertEqual(self.board.state("acme", CASE)["next"], ["reckon", "compose"])
        self.board.during = None
        self.assertEqual(self.deliver("resume")[1]["outcome"], "drained_off")   # still off: it stays drained
        self.switch("on")
        self.assertEqual(self.deliver("resume")[1]["outcome"], "waiting")       # on again: it goes on to the seat

    def test_a_delivery_out_of_time_answers_503_and_the_next_goes_on(self):
        def time_passes(node):
            self.clock.t += worker.WORK_BUDGET_S / 2
        self.board.during = time_passes
        status, row = self.deliver("open")                      # 400 s pass at the lead's step's end
        self.assertEqual((status, row["outcome"]), (503, "continues"))          # Pub/Sub delivers it again
        self.assertEqual(self.board.state("acme", CASE)["next"], ["scout", "reckon", "compose"])
        self.assertEqual(self.queue_view()["stage"], "working")
        self.board.during = None
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], self.board.runs), (204, "waiting", ["start", "continue"]))
        # The budget holds across deliveries: the second treasurer was given what the first had not been granted.
        self.assertEqual(self.board.contexts[-1]["granted_before"], {"calls": 4.0, "inr": 2.0, "seconds": 50.0})
        self.assertEqual(self.lease()["spent"]["calls"], 4)
        self.assertIs(self.board.contexts[-1]["settings"], self.deps.settings)   # the graph can read the switch

    def test_shadow_hands_nothing_over(self):
        self.switch("shadow")
        self.deliver("open")
        self.answers("payroll2@acme.example")
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"], row["mode"]), (204, "shadow", "shadow"))
        self.assertEqual(self.payroll(), [])
        view = self.queue_view()
        self.assertEqual((view["stage"], view["handover"]["written"]), ("shadow", False))
        self.assertEqual(self.lease()["state"], "done")

    def test_the_switch_turned_off_before_the_write_holds_it(self):
        self.deliver("open")
        self.answers("payroll2@acme.example")

        def turned_off(node):
            if node == "hand_over":
                self.switch("off")
        self.board.during = turned_off
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"]), (204, "held_off"))
        self.assertEqual(self.payroll(), [])
        self.board.during = None
        self.switch("on")
        self.assertEqual(self.deliver("resume")[1]["outcome"], "handed_over")      # the board ended: the write is due
        self.assertEqual(len(self.payroll()), 1)

    def test_the_hand_over_is_idempotent_on_its_key(self):
        self.deliver("open")
        self.answers("payroll1@acme.example", "payroll2@acme.example")    # the opener's own refused, then a second
        real = leases.release
        crashed = []

        def dies_once(*a, **k):
            if not crashed:
                crashed.append(1)
                raise RuntimeError("the instance stopped")
            return real(*a, **k)
        with patch.object(leases, "release", dies_once):
            status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"]), (503, "error"))       # after the write, before the lease let go
        self.assertEqual(len(self.payroll()), 1)
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"]), (204, "handed_over_before"))
        [pay] = self.payroll()
        self.assertEqual(pay["settlement"]["signed_by"], "payroll2@acme.example")
        record = self.board.state("acme", CASE)["values"]["handover"]
        again, fresh = worker.hand_over(self.db, the_case(), record, now=T0 + timedelta(days=1))
        self.assertEqual((fresh, again["created_at"]), (False, pay["created_at"]))   # the first, unchanged
        for bad in ({**record, "key": "ff-acme"}, {**record, "tenant": "zeta"}, {**record, "signed_by": None}):
            with self.assertRaises(ValueError):
                worker.hand_over(self.db, the_case(), bad)
        self.db.collection(worker.QUEUE).document("b" * 32).set({"tenant": "zeta"})
        with self.assertRaises(ValueError):                                   # a key another company's case holds
            worker.hand_over(self.db, the_case(), {**record, "key": "b" * 32})

    def test_a_resume_answers_each_seat_once(self):
        self.deliver("open")
        self.answers("payroll1@acme.example", "payroll2@acme.example")
        self.board.records = False                    # a seat that keeps no decision: the next answer is never sent
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"], self.board.runs), (204, "waiting", ["start", "resume"]))
        self.assertEqual(self.deliver("open", "1" * 32)[1]["outcome"], "no_case")
        self.db.collection(worker.CASE_FILES).document("1" * 32).set(the_case("1" * 32))
        self.assertEqual(self.deliver("resume", "1" * 32)[1]["outcome"], "not_open")   # only an open starts a case

    def test_the_case_file_holds_what_the_seat_asks(self):
        self.deliver("open")
        asks = self.case_file()["asks"]
        self.assertEqual(list(asks), ["sign_off"])                              # the seat's own list's name
        self.assertEqual({k: asks["sign_off"][k] for k in ("seat", "used", "refused")},
                         {"seat": "payroll_approver", "used": 0, "refused": None})
        self.assertEqual(asks["sign_off"]["request"], {**FakeBoard.SIGN_OFF, "case": CASE})   # as the graph asked
        for never in ("asks", "statement", "request"):                         # the projection carries none of it
            self.assertNotIn(never, json.dumps(self.queue_view(), default=str))
        before = len(self.db.writes)
        self.assertEqual(self.deliver("open")[1]["outcome"], "skipped")
        self.assertNotIn(("update", f"{worker.CASE_FILES}/{CASE}"), self.db.writes[before:])   # unchanged: not rewritten
        self.answers("payroll1@acme.example")                     # the opener's own sign-off: the board refuses it
        self.deliver("resume")
        asked = self.case_file()["asks"]["sign_off"]
        self.assertEqual((asked["used"], asked["refused"]),
                         (1, "the person who opened the case cannot sign it: a second person signs"))
        self.assertEqual([a["email"] for a in self.case_file()["seats"]["sign_off"]], ["payroll1@acme.example"])
        self.answers("payroll1@acme.example", "payroll2@acme.example")
        self.assertEqual(self.deliver("resume")[1]["outcome"], "handed_over")
        self.assertEqual(self.case_file()["asks"], {})                           # no seat waits any more

    def test_the_desk_starts_a_case_and_a_second_person_signs_it(self):
        import casework_desk                                   # services/chat/casework_desk.py
        self.db.docs.pop(f"{worker.CASE_FILES}/{CASE}")
        desk_case(self.db)
        topic, facts = Topic(), {**{k: v for k, v in BASE["facts"].items() if k != "proposed"}, "proposed": []}
        with patch.object(cases, "_fs", lambda: LOCAL_FS), patch.object(cases, "_flush", lambda db, cid: None), \
                patch.object(casework_desk.log, "info", lambda *a: None):
            casework_desk.start(self.db, "acme", PAY1, ["payroll"], CASE, facts, ON, now=T0, session=topic)
            self.assertEqual(self.queue_view()["stage"], "queued")
            status, row = topic.push(self.deps)                     # the open, as the worker reads it
            self.assertEqual((status, row["action"], row["outcome"], row["stage"]),
                             (204, "open", "waiting", "awaiting_sign_off"))
            self.assertEqual(self.board.state("acme", CASE)["values"]["case"]["opened_by"]["email"], PAY1)
            mine = casework_desk.view(self.db, "acme", PAY1, ["payroll"], CASE, ON)
            theirs = casework_desk.view(self.db, "acme", PAY2, ["payroll"], CASE, ON)
            self.assertEqual((mine["opened_by_you"], mine["can_sign"], theirs["can_sign"]), (True, False, True))
            self.assertEqual(theirs["seat"]["statement"], FakeBoard.SIGN_OFF["statement"])
            with self.assertRaises(cases.CaseError) as refused:     # four eyes, before the board sees it
                casework_desk.sign(self.db, "acme", PAY1, ["payroll"], CASE, "approve", "", [], ON, session=topic)
            self.assertEqual(refused.exception.status, 403)
            casework_desk.sign(self.db, "acme", PAY2, ["payroll"], CASE, "approve", "", [], ON, now=T0, session=topic)
            status, row = topic.push(self.deps)                     # the resume
            self.assertEqual((status, row["action"], row["outcome"]), (204, "resume", "handed_over"))
        self.assertEqual(len(topic.data), 2)
        [pay] = self.payroll()
        self.assertEqual((pay["requester"], pay["settlement"]["signed_by"]), (PAY1, PAY2))
        self.assertEqual(self.case_file()["asks"], {})

    def test_the_desk_answers_every_seat_the_worker_asks(self):
        # The lead's plan departs and a contested point follows the hand-over: the opener reviews the plan, a second
        # payroll person signs, a legal reviewer rules, each from the Desk, and the worker takes each from its own list.
        import casework_desk
        self.db.docs.pop(f"{worker.CASE_FILES}/{CASE}")
        desk_case(self.db)
        self.board.plan_review = self.board.ruling = True
        topic, facts = Topic(), {**{k: v for k, v in BASE["facts"].items() if k != "proposed"}, "proposed": []}
        with patch.object(cases, "_fs", lambda: LOCAL_FS), patch.object(cases, "_flush", lambda db, cid: None), \
                patch.object(casework_desk.log, "info", lambda *a: None):
            casework_desk.start(self.db, "acme", PAY1, ["payroll"], CASE, facts, ON, now=T0, session=topic)
            status, row = topic.push(self.deps)
            self.assertEqual((status, row["outcome"], row["stage"]), (204, "waiting", "awaiting_plan_review"))
            plan = casework_desk.view(self.db, "acme", PAY1, ["payroll"], CASE, ON)
            self.assertEqual((plan["plan"]["departures"], plan["can_review"], plan["seat"]), (["bench"], True, None))
            with self.assertRaises(cases.CaseError) as refused:     # the opener's alone, before the board sees it
                casework_desk.review(self.db, "acme", PAY2, ["payroll"], CASE, "approve", "", ON, session=topic)
            self.assertEqual(refused.exception.status, 403)
            casework_desk.review(self.db, "acme", PAY1, ["payroll"], CASE, "approve", "", ON, now=T0, session=topic)
            status, row = topic.push(self.deps)                     # the plan approved: the board runs to the sign-off
            self.assertEqual((status, row["outcome"], row["stage"]), (204, "waiting", "awaiting_sign_off"))
            casework_desk.sign(self.db, "acme", PAY2, ["payroll"], CASE, "approve", "", [], ON, now=T0, session=topic)
            status, row = topic.push(self.deps)                     # signed and handed over; the point waits
            self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over", "awaiting_ruling"))
            self.assertEqual(self.case_file()["asks"]["legal"]["request"]["point"], "gratuity_deemed_fifth_year")
            with self.assertRaises(cases.CaseError) as refused:     # a payroll person does not rule
                casework_desk.rule(self.db, "acme", PAY2, ["payroll"], CASE, "gratuity_deemed_fifth_year", "deemed",
                                   "a reason", ON, session=topic)
            self.assertEqual(refused.exception.status, 403)
            casework_desk.rule(self.db, "acme", GRC, ["grc_member"], CASE, "gratuity_deemed_fifth_year", "deemed",
                               "the fifth year is deemed", ON, now=T0, session=topic)
            status, row = topic.push(self.deps)
            self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over_before", "handed_over"))
        self.assertEqual(len(topic.data), 4)                           # open, then one resume an answer
        self.assertEqual([(d["seat"], d["email"], d["accepted"]) for d in self.decisions()],
                         [("initiator", PAY1, True), ("payroll_approver", PAY2, True), ("legal_reviewer", GRC, True)])
        self.assertEqual(sorted(self.case_file()["seats"]), ["legal", "plan_review", "sign_off"])
        self.assertEqual((self.case_file()["asks"], self.lease()["state"], len(self.payroll())), ({}, "done", 1))

    def test_the_desk_gives_the_fact_a_case_waits_for(self):
        import casework_desk
        desk_case(self.db)                                        # the leaver's case, sent from the Desk
        lacking = {k: v for k, v in BASE["facts"].items() if k != "monthly_wage"}
        self.db.collection(worker.CASE_FILES).document(CASE).set({**the_case(), "facts": lacking})   # by an operator
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "needs_fact", "needs_fact"))
        topic = Topic()
        with patch.object(cases, "_fs", lambda: LOCAL_FS), patch.object(cases, "_flush", lambda db, cid: None), \
                patch.object(casework_desk.log, "info", lambda *a: None):
            seen = casework_desk.view(self.db, "acme", PAY1, ["payroll"], CASE, ON)
            self.assertEqual((seen["asked"], seen["can_supply"], seen["pending"]), (["monthly_wage"], True, False))
            with self.assertRaises(cases.CaseError) as refused:      # the opener gives it, and nobody else
                casework_desk.supply(self.db, "acme", PAY2, ["payroll"], CASE, {"monthly_wage": 52000}, ON,
                                     session=topic)
            self.assertEqual(refused.exception.status, 403)
            casework_desk.supply(self.db, "acme", PAY1, ["payroll"], CASE, {"monthly_wage": 52000}, ON, now=T0,
                                 session=topic)
            self.assertTrue(casework_desk.view(self.db, "acme", PAY1, ["payroll"], CASE, ON)["pending"])
            status, row = topic.push(self.deps)                     # the resume, as the worker reads it
            self.assertEqual((status, row["action"], row["outcome"], row["stage"]),
                             (204, "resume", "waiting", "awaiting_sign_off"))
            after = casework_desk.view(self.db, "acme", PAY1, ["payroll"], CASE, ON)
            self.assertEqual((after["asked"], after["pending"]), ([], False))
        self.assertEqual(self.board.runs, ["start", "supply"])
        self.assertEqual(self.board.state("acme", CASE)["values"]["case"]["facts"]["monthly_wage"], 52000)
        self.assertEqual(list(self.case_file()["asks"]), ["sign_off"])

    def test_each_seat_takes_its_own_answers(self):
        # A departing plan waits for the opener first: the second payroll person's sign-off is not spent on it.
        self.board.plan_review = True
        self.answers("payroll2@acme.example")
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "waiting", "awaiting_plan_review"))
        self.assertEqual(self.deliver("resume")[1]["stage"], "awaiting_plan_review")    # nobody reviewed the plan
        self.assertEqual(self.decisions(), [])
        self.assertEqual(list(self.case_file()["asks"]), ["plan_review"])
        self.assertEqual(self.queue_view()["stage"], "awaiting_plan_review")
        self.seat("plan_review", {"email": "payroll1@acme.example", "roles": ["payroll"], "tenant": "acme",
                                  "decision": "approve"})
        status, row = self.deliver("resume")                     # the plan approved, then the sign-off: seat by seat
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over", "handed_over"))
        self.assertEqual([(d["seat"], d["accepted"]) for d in self.decisions()],
                         [("initiator", True), ("payroll_approver", True)])
        self.assertEqual(self.case_file()["asks"], {})

    # THE SEARCHES: rag-api woken before a live run that may send scouts
    def woken(self) -> list:
        """documind_tools.wake() stood in for: each call records the board's runs so far, so a test sees it came
        before the run."""
        calls = []

        def wake(timeout_s=None):
            calls.append(list(self.board.runs))
            return {"status": 200, "s": 0.4}
        p = patch.object(documind_tools, "wake", wake)
        p.start()
        self.addCleanup(p.stop)
        return calls

    def test_a_live_open_wakes_rag_api_before_the_board_runs(self):
        self.board.live, woke, lines = True, self.woken(), []
        with patch.object(worker.log, "info", lambda m, *a: lines.append(m)):
            status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "waiting", "awaiting_sign_off"))
        self.assertEqual(woke, [[]])                              # once, before the board's first run
        self.assertEqual([json.loads(m) for m in lines if '"casework_woke"' in str(m)],
                         [{"event": "casework_woke", "tenant": "acme", "case": CASE, "status": 200, "s": 0.4}])
        self.answers("payroll2@acme.example")
        self.assertEqual(self.deliver("resume")[1]["stage"], "handed_over")
        self.assertEqual(woke, [[]])                              # a resume at the sign-off searches nothing

    def test_a_resume_at_the_plan_review_wakes_it_and_an_offline_board_never_does(self):
        self.board.plan_review, woke = True, self.woken()
        self.assertEqual(self.deliver("open")[1]["stage"], "awaiting_plan_review")
        self.assertEqual(woke, [])                                # an offline board: nothing to wake
        self.board.live = True
        self.seat("plan_review", {"email": "payroll1@acme.example", "roles": ["payroll"], "tenant": "acme",
                                  "decision": "approve"})
        self.assertEqual(self.deliver("resume")[1]["stage"], "awaiting_sign_off")
        self.assertEqual(woke, [["start"]])                       # the approved plan sends the scouts: woken first

    def test_a_failed_wake_up_changes_nothing(self):
        self.board.live = True
        with patch.object(documind_tools, "wake", lambda timeout_s=None: {"status": None, "s": 60.0}):
            status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "waiting", "awaiting_sign_off"))
        self.assertEqual(self.board.runs, ["start"])

    def test_a_ruling_waits_after_the_hand_over_and_the_wages_do_not(self):
        self.board.ruling = True
        self.deliver("open")
        self.answers("payroll2@acme.example")
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over", "awaiting_ruling"))
        [pay] = self.payroll()                                    # the pay-now track is the payroll queue's already
        self.assertEqual((self.lease()["state"], self.queue_view()["handover"]),
                         ("idle", {"key": pay["case_id"], "written": True}))     # not done: a ruling waits
        self.assertEqual(list(self.case_file()["asks"]), ["legal"])
        status, row = self.deliver("resume")                     # nobody has ruled yet: written once, still waiting
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over_before", "awaiting_ruling"))
        self.seat("legal", {"email": "grc@acme.example", "roles": ["grc_member"], "tenant": "acme",
                            "decision": "decide", "reading": "deemed", "reason": "the fifth year is deemed"})
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over_before", "handed_over"))
        self.assertEqual((len(self.payroll()), self.lease()["state"], self.case_file()["asks"]), (1, "done", {}))
        # A switch turned off while a ruling waits holds a hand-over not yet written, as it holds an ended board's.
        other = "6a2d1f8b0c4e5d3f9b7a1c2e4d6f8a0b"
        self.db.collection(worker.CASE_FILES).document(other).set(
            {**the_case(other), "seats": {"sign_off": [{"email": "payroll2@acme.example", "roles": ["payroll"],
                                                        "tenant": "acme", "decision": "approve"}]}})
        self.deliver("open", other)

        def turned_off(node):
            if node == "hand_over":
                self.switch("off")
        self.board.during = turned_off
        self.assertEqual(self.deliver("resume", other)[1]["outcome"], "held_off")
        self.assertEqual(len(self.payroll()), 1)

    def test_the_projection_writes_only_the_tenants_own_queue_record(self):
        self.db.docs.pop(f"{worker.QUEUE}/{CASE}")
        self.deliver("open")
        self.assertIsNone(self.db.doc(f"{worker.QUEUE}/{CASE}"))                 # never made
        self.assertEqual(self.lease()["view"]["stage"], "awaiting_sign_off")   # the lease keeps the view
        self.db.collection(worker.QUEUE).document(CASE).set({"tenant": "zeta"})
        self.deliver("drain")
        self.assertEqual(self.db.doc(f"{worker.QUEUE}/{CASE}"), {"tenant": "zeta"})   # never another company's
        self.assertTrue(worker.project(self.db, "zeta", CASE, {"stage": "x"}))

    def test_a_case_file_that_is_not_the_messages_is_never_run(self):
        self.db.collection(worker.CASE_FILES).document(CASE).set(the_case(tenant="zeta"))
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], self.board.runs, self.lease()), (204, "not_this_tenant", [], {}))
        self.db.collection(worker.CASE_FILES).document(CASE).set({**the_case(), "id": "ff-acme-e3-baseline"})
        self.assertEqual(self.deliver("open")[1]["outcome"], "not_this_case")
        self.assertEqual(self.deliver("open", "0" * 32)[1]["outcome"], "no_case")

    def test_an_unread_switch_is_a_503_and_failures_end_after_five(self):
        def unwell(tenant):
            raise RuntimeError("firestore is unwell")
        status, row = worker.work({"tenant": "acme", "case_id": CASE, "action": "open"},
                                  worker.Deps(self.db, self.board, unwell, self.clock))
        self.assertEqual((status, row["outcome"], self.lease()), (503, "switch_unread", {}))
        self.board.fail = worker.MAX_FAILURES
        got = [self.deliver("open") for _ in range(worker.MAX_FAILURES)]
        self.assertEqual([(s, r["outcome"]) for s, r in got], [(503, "error")] * 4 + [(204, "failed")])
        self.assertEqual((self.queue_view()["stage"], self.lease()["failures"]), ("failed", 5))
        self.assertEqual(self.deliver("open")[1]["outcome"], "waiting")      # a later message tries again

    def test_the_payroll_case_is_the_queues_own_record(self):
        record = {"key": "c" * 32, "tenant": "acme", "statement": "Full and final settlement statement.",
                  "pay_now": ["wages_due"], "dispute": ["notice_pay_recovery"], "signed_by": "payroll2@acme.example",
                  "clocks": [{"clock": "wages_due", "due": "2026-12-08", "cites": "Code on Wages, 2019, s.17(2)"}],
                  "points": [{"point": "notice_pay_recovery", "to": "legal_reviewer", "basis": "x"}]}
        rec = worker.payroll_case(the_case(), record, T0)
        self.assertEqual(rec["due_at"], datetime(2026, 12, 8, 23, 59, 59, tzinfo=cases.IST))
        self.assertEqual((rec["sla_basis"], rec["requester"], rec["statutory_flags"]),
                         ("Code on Wages, 2019, s.17(2)", "payroll1@acme.example", []))
        self.assertEqual([p["action"] for p in rec["audit_pending"]], ["case.open"])
        self.assertEqual(cases.access(rec, "payroll2@acme.example", ["payroll"]), (True, True))   # the queue reads it
        self.assertEqual(cases.access(rec, "someone@acme.example", ["employee"]), (False, False))
        self.assertEqual(cases.view(rec)["case_id"], "c" * 32)
        late = worker.payroll_case(the_case(), record, datetime(2026, 12, 10, 5, 0, tzinfo=timezone.utc))
        self.assertEqual(late["statutory_flags"], [cases.EXIT_LATE])        # past s.17(2)'s two working days


class TheWakeUp(unittest.TestCase):
    """shared/documind_tools.wake(): one GET /health with the caller's ID token, a failure as data, nothing on the local
    lane, and a wait the delivery's own budget holds (worker.py, THE SEARCHES)."""

    def setUp(self):
        for name in ("info", "warning"):
            p = patch.object(documind_tools.logger, name, lambda *a: None)
            p.start()
            self.addCleanup(p.stop)

    def test_one_get_to_health_and_a_failure_as_data(self):
        seen = []

        class Answer:
            status_code = 200

        def get(url, headers=None, timeout=None):
            seen.append((url, headers, timeout))
            return Answer()

        def cold(*a, **k):
            raise documind_tools.requests.ConnectionError("the instance is starting")

        def no_token(audience):
            raise RuntimeError("no metadata server")
        lane = (patch.object(documind_tools, "PROFILE", "gcp"),
                patch.object(documind_tools, "_id_token", lambda audience: "token"))
        with lane[0], lane[1], patch.object(documind_tools.requests, "get", get):
            self.assertEqual(documind_tools.wake(5)["status"], 200)
        self.assertEqual(seen, [(f"{documind_tools.RAG_API_URL}/health", {"Authorization": "Bearer token"}, 5)])
        with lane[0], lane[1], patch.object(documind_tools.requests, "get", cold):
            self.assertIsNone(documind_tools.wake(5)["status"])
        with lane[0], patch.object(documind_tools, "_id_token", no_token):
            self.assertIsNone(documind_tools.wake(5)["status"])
        with patch.object(documind_tools, "PROFILE", "local"), patch.object(documind_tools.requests, "get", get):
            self.assertEqual(documind_tools.wake(5), {"status": None, "s": 0.0})
        self.assertEqual(len(seen), 1)                            # the local lane sent nothing

    def test_the_wait_fits_inside_a_delivery(self):
        self.assertEqual(documind_tools.WAKE_S, 60.0)              # the default: a cold start took 36 to 52 s
        self.assertLess(documind_tools.WAKE_S, worker.WORK_BUDGET_S)
        self.assertLessEqual(worker.WORK_BUDGET_S + worker.STEP_MAX_S, worker.ACK_DEADLINE_S)
        self.assertNotIn(documind_tools.wake, documind_tools.TOOLS)          # a worker's call: no model is offered it


class TheTerraform(unittest.TestCase):
    TF = read("terraform", "casework.tf")

    def blocks(self, text=None) -> list[tuple[str, str, str]]:
        return re.findall(r'^resource "(\w+)" "(\w+)" \{\n(.*?)^\}', text or self.TF, re.M | re.S)

    def block(self, kind: str, name: str) -> str:
        return next(b for k, n, b in self.blocks() if (k, n) == (kind, name))

    def test_every_resource_waits_for_var_casework(self):
        variables = read("terraform", "variables.tf")
        self.assertRegex(variables, r'variable "casework" \{\n  type += bool\n  default += false\n')
        self.assertRegex(variables, r'variable "casework_image" \{\n  type += string\n  default += ""\n')
        self.assertRegex(self.TF, r'(?m)^  casework_service = var\.casework && var\.casework_image != ""$')
        self.assertGreaterEqual(len(self.blocks()), 12)
        for kind, name, body in self.blocks():
            self.assertRegex(body, r"^  count +=( var\.casework| local\.casework_service) \? 1 : 0\n", name)
        for kind, name in (("google_cloud_run_v2_service", "casework"),     # the service waits for its image as well
                           ("google_cloud_run_v2_service_iam_member", "casework_push_invoker")):
            self.assertRegex(self.block(kind, name), r"^  count += local\.casework_service ")
        self.assertNotRegex(self.TF, r"(?m)^(variable|output) ")                # declared in variables.tf

    def test_the_push_subscription_and_who_mints_its_token(self):
        sub = self.block("google_pubsub_subscription", "casework_push")
        self.assertIn(f'name  = "{worker.SUBSCRIPTION}"', sub)
        self.assertIn('push_endpoint = "${local.casework_url}/work"', sub)
        self.assertIn("service_account_email = google_service_account.caseworkpush[0].email", sub)
        self.assertIn("audience              = local.casework_url", sub)
        self.assertRegex(sub, r'(?m)^  expiration_policy \{\n    ttl = ""\n  \}$')     # test_infrastructure's rule
        self.assertNotIn("dead_letter_policy", sub)
        self.assertEqual(int(re.search(r"(?m)^  ack_deadline_seconds += (\d+)$", sub).group(1)), worker.ACK_DEADLINE_S)
        self.assertIn(f'account_id   = "{worker.PUSH_ACCOUNT}"', self.block("google_service_account", "caseworkpush"))
        grants = [(k, n, b) for k, n, b in self.blocks() if "caseworkpush" in b and k != "google_pubsub_subscription"
                  and k != "google_service_account"]
        self.assertEqual([(k, n) for k, n, _ in grants], [
            ("google_service_account_iam_member", "pubsub_mints_caseworkpush_token"),
            ("google_cloud_run_v2_service_iam_member", "casework_push_invoker")])
        self.assertIn('role               = "roles/iam.serviceAccountTokenCreator"', grants[0][2])
        self.assertIn("@gcp-sa-pubsub.iam.gserviceaccount.com", grants[0][2])     # Pub/Sub's agent, and nobody else
        self.assertIn('role     = "roles/run.invoker"', grants[1][2])             # the push account: the one invoker
        self.assertEqual(sum("roles/run.invoker" in b for _, _, b in self.blocks()), 1)

    def test_the_workers_roles_are_its_least(self):
        project = {re.search(r'role += "([^"]+)"', b).group(1): b for k, n, b in self.blocks()
                   if k == "google_project_iam_member"}
        self.assertEqual(sorted(project), ["roles/aiplatform.user", "roles/cloudsql.client", "roles/cloudtrace.agent",
                                           "roles/datastore.user", "roles/logging.logWriter"])
        for body in project.values():
            self.assertIn("google_service_account.casework[0].email", body)        # never the push account
        self.assertIn('expression  = "resource.name == \\"projects/${var.project_id}/databases/(default)\\""',
                      project["roles/datastore.user"])
        code = "\n".join(ln for ln in self.TF.splitlines() if not ln.lstrip().startswith("#"))
        # One Pub/Sub grant, on the topic: the chat service publishes the Desk's start and sign-off. The worker and the
        # push account publish nothing, and nobody edits or administers the topic.
        self.assertEqual(re.findall(r'"(roles/pubsub\.\w+)"', code), ["roles/pubsub.publisher"])
        publisher = self.block("google_pubsub_topic_iam_member", "chat_publishes_casework")
        for line in ("count  = var.casework ? 1 : 0", "topic  = google_pubsub_topic.casework[0].id",
                     'member = "serviceAccount:${google_service_account.chat.email}"'):
            self.assertIn(line, publisher)
        dsn = self.block("google_secret_manager_secret_iam_member", "casework_dsn")
        self.assertIn("secret_id = google_secret_manager_secret.checkpoint_dsn.id", dsn)
        self.assertIn('"roles/secretmanager.secretAccessor"', dsn)

    def test_the_service(self):
        svc = self.block("google_cloud_run_v2_service", "casework")
        self.assertIn('name                = "documind-casework"', svc)
        self.assertIn("deletion_protection = false", svc)            # the provider's own default is true: make down
        self.assertIn(f'timeout                          = "{worker.ACK_DEADLINE_S}s"', svc)
        self.assertIn("max_instance_request_concurrency = 1", svc)
        # Cloud Run fills the service's own scaling block with zeros; left unignored, every plan after the apply is a drift
        self.assertIn("ignore_changes = [client, client_version, scaling]", svc)
        self.assertIn("image = var.casework_image", svc)
        self.assertIn("secret  = google_secret_manager_secret.checkpoint_dsn.secret_id", svc)
        self.assertIn("instances = [google_sql_database_instance.checkpoint.connection_name]", svc)
        for name, value in (("SELF_URL", "local.casework_url"), ("RAG_API_URL", "local.casework_rag_url"),
                            ("DOCUMIND_PROFILE", '"gcp"'), ("GOOGLE_CLOUD_PROJECT", "var.project_id")):
            self.assertRegex(svc, rf'name  = "{name}"\n +value = {re.escape(value)}\n')
        self.assertIn('"https://documind-casework-${data.google_project.current.number}.${var.region}.run.app"',
                      self.TF)

    def test_every_role_calls_the_model_the_lane_names(self):
        # One setting for the Desk agent and every Case Room role: DESK_AGENT_MODEL in the worker, CASEWORK_MODEL on
        # make plan, the lane's model unless named (LANE_MODEL in mk/lane.mk: gemini-3.6-flash, or gemini-3.1-flash-lite
        # on a project that answers it with a 404).
        self.assertRegex(read("terraform", "variables.tf"),
                         r'variable "casework_model" \{\n  type += string\n  default += "gemini-3\.6-flash"\n')
        self.assertRegex(self.block("google_cloud_run_v2_service", "casework"),
                         r'name  = "DESK_AGENT_MODEL"\n +value = var\.casework_model\n')
        mk = read("mk", "casework.mk")
        self.assertIn("\nCASEWORK_MODEL ?= gemini-3.6-flash\n", mk)
        lane = read("mk", "lane.mk")
        self.assertIn("\nLANE_MODEL ?= gemini-3.6-flash\n", lane)
        self.assertIn("\nifeq ($(origin CASEWORK_MODEL),file)\nCASEWORK_MODEL = $(LANE_MODEL)\nendif\n", lane)
        self.assertIn(" -var casework_model=$(CASEWORK_MODEL)\n", mk)
        from shared import prices
        paths = [str(KIT / "services" / "casework"), str(KIT / "commands"), str(KIT / "services" / "chat"), str(KIT)]
        code = (f"import sys; sys.path[:0] = {paths!r}; import case_room, desk_routes; "
                "print(case_room.MODEL, desk_routes.AGENT_MODEL)")
        for named, expected in ((None, "gemini-3.6-flash"), ("gemini-3.1-flash-lite", "gemini-3.1-flash-lite")):
            env = {k: v for k, v in os.environ.items() if k != "DESK_AGENT_MODEL"}
            if named:
                env["DESK_AGENT_MODEL"] = named
            out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=120)
            self.assertEqual(out.returncode, 0, out.stderr[-2000:])
            self.assertEqual(out.stdout.split(), [expected, expected])            # the Case Room and the Desk agree
            self.assertIn(expected, prices.PRICES)                                  # and the treasurer can price it

    def test_the_clock_fits_the_ack_deadline(self):
        self.assertLess(worker.WORK_BUDGET_S + worker.STEP_MAX_S, worker.ACK_DEADLINE_S)
        self.assertGreater(leases.LEASE_S, worker.STEP_MAX_S)          # a live worker renews before it expires
        self.assertLess(leases.LEASE_S, worker.ACK_DEADLINE_S)        # a dead one's has expired when Pub/Sub retries
        slowest = max(s for _, _, s in cr.SLICES.values())
        self.assertGreater(worker.STEP_MAX_S, slowest)
        self.assertIn('"-t", "600"', read("services", "casework", "Dockerfile"))

    def test_the_authorization_gate_still_holds(self):
        tools = KIT.parent / "tools" / "check_authz.py"
        if not tools.exists():                                    # the learner's kit has no tools/
            self.skipTest("tools/check_authz.py is the authoring repository's")
        spec = importlib.util.spec_from_file_location("check_authz_for_casework", tools)
        authz = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(authz)
        tf = {f"terraform/{p.name}": p.read_text(encoding="utf-8") for p in sorted((KIT / "terraform").glob("*.tf"))}
        texts = {"Makefile": read("Makefile"), **tf}
        for sub, ext in (("mk", ".mk"), ("commands", ".sh"), ("commands", ".py")):
            texts.update({f"{sub}/{p.name}": p.read_text(encoding="utf-8")
                          for p in sorted((KIT / sub).glob(f"*{ext}"))})
        self.assertEqual(authz.minting_as(texts, authz.GCHAT), [])
        self.assertEqual(authz.gchat_door_problems(tf, texts), [])
        # Only Pub/Sub's agent may mint as the push account: its one grant is the gate's only line about it.
        push = authz.minting_as(texts, worker.PUSH_ACCOUNT)
        self.assertEqual(len(push), 1, push)
        self.assertIn("pubsub_mints_caseworkpush_token grants roles/iam.serviceAccountTokenCreator", push[0])
        # The worker's own account: its five project roles, and no line that mints as it.
        own = authz.minting_as(texts, "documind-casework-sa")
        self.assertEqual(len(own), 5, own)
        self.assertTrue(all(f.endswith("gives documind-casework-sa a project role") for f in own), own)
        # The topic's one publisher is the chat service's account (the Desk's start and sign-off), and the gate says so
        # when a second publisher, a script's grant or another invoker of the worker appears.
        self.assertEqual(authz.casework_publish_problems(tf, texts), [])
        extra = tf["terraform/casework.tf"] + ('\nresource "google_pubsub_topic_iam_member" "ui_publishes_casework" {\n'
                                               '  count  = var.casework ? 1 : 0\n  topic  = google_pubsub_topic.casework[0].id\n'
                                               '  role   = "roles/pubsub.publisher"\n'
                                               '  member = "serviceAccount:${google_service_account.ui.email}"\n}\n')
        self.assertEqual(len(authz.casework_publish_problems({**tf, "terraform/casework.tf": extra}, texts)), 1)
        script = {**texts, "commands/x.sh": "gcloud pubsub topics add-iam-policy-binding documind-casework "
                                             "--member=serviceAccount:documind-ui-sa@p.iam.gserviceaccount.com\n"}
        self.assertEqual(len(authz.casework_publish_problems(tf, script)), 1)
        gone = tf["terraform/casework.tf"].replace('resource "google_pubsub_topic_iam_member" "chat_publishes_casework"',
                                                   'resource "google_pubsub_topic_iam_member" "x"').replace(
            "google_service_account.chat.email", "google_service_account.casework[0].email")
        self.assertEqual(len(authz.casework_publish_problems({**tf, "terraform/casework.tf": gone}, texts)), 1)


class TheBuild(unittest.TestCase):
    def pins(self, *parts) -> dict:
        out = {}
        for ln in read(*parts).splitlines():
            m = re.match(r"^([A-Za-z0-9_.\-]+)(\[[\w,\-]+\])?==([\w.]+)\s*$", ln.split("#", 1)[0].strip())
            if m:
                out[m.group(1)] = m.group(3)
        return out

    def test_the_requirements_are_the_chat_services_pins(self):
        mine = self.pins("services", "casework", "requirements.txt")
        chat = self.pins("services", "chat", "requirements.txt")
        api = self.pins("services", "rag-api", "requirements.txt")
        traces = {k for k in mine if k.startswith("opentelemetry")}
        self.assertEqual(traces, {"opentelemetry-api", "opentelemetry-sdk", "opentelemetry-exporter-gcp-trace"})
        self.assertEqual({k: api.get(k) for k in traces}, {k: mine[k] for k in traces})        # rag-api's, as it traces
        mine = {k: v for k, v in mine.items() if k not in traces}
        self.assertTrue(mine)
        self.assertEqual({k: chat.get(k) for k in mine}, mine)
        self.assertNotIn("google-adk", mine)                                  # no brain and no peer run here
        face = "a2a-sdk[http-server]==1.1.2"                                    # the face's server: the peer's own pin
        self.assertIn(face, read("services", "casework", "requirements.txt").splitlines())
        self.assertIn(face, read("services", "agent", "requirements.txt").splitlines())

    def test_the_image_is_laid_out_as_deploy_is(self):
        df = read("services", "casework", "Dockerfile")
        for line in ("COPY --chown=app:app shared/ ./shared/", "COPY --chown=app:app services/chat/ ./services/chat/",
                     "COPY --chown=app:app commands/case_room.py commands/case_board.py commands/agent_patterns.py "
                     "./commands/", "COPY --chown=app:app services/casework/ ./services/casework/",
                     "WORKDIR /app/services/casework", '"-w", "1"'):
            self.assertIn(line, df)
        spec = importlib.util.spec_from_file_location("validate_for_casework", KIT / "validate.py")
        validate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(validate)
        svc = KIT / "services" / "casework"
        self.assertEqual(validate.docker_context(svc), (KIT, []))     # every COPY source is in deploy/
        copied = validate.copied_modules(svc)
        self.assertLessEqual({"case_room", "case_board", "agent_patterns", "limits", "desk_agent", "tools",
                              "case_seats", "case_bench", "case_tools", "case_archivist", "case_a2a"}, copied)
        # Closed: every module of commands/ that a copied one imports, anywhere in its code, is copied too (the image
        # once lacked case_seats and case_bench, which case_room imports, and no import check reads a copied module).
        todo, seen = sorted(m for m in copied if (KIT / "commands" / f"{m}.py").is_file()), set()
        while todo:
            m = todo.pop()
            if m in seen:
                continue
            seen.add(m)
            for top, relative in validate.top_imports(ast.parse(read("commands", f"{m}.py"))):
                if not relative and (KIT / "commands" / f"{top}.py").is_file():
                    self.assertIn(top, copied, f"commands/{m}.py imports {top}, which the image does not copy")
                    todo.append(top)
        self.assertIn("case_a2a", seen)
        # The chat image copies the seats' contracts alone, so the Desk checks a sign-off by the board's own rule
        # (services/chat/casework_desk.py); they import nothing else of commands/.
        self.assertEqual(validate.copied_modules(KIT / "services" / "chat"), {"case_seats"})
        self.assertFalse({top for top, _ in validate.top_imports(ast.parse(read("commands", "case_seats.py")))
                          if (KIT / "commands" / f"{top}.py").is_file()})
        del validate.results[:]
        validate.check_imports()
        self.assertEqual(validate.results[-1][:2], ("imports", "PASS"), validate.results[-1])

    def test_the_image_holds_the_kit_file_a_live_case_reads(self):
        # 9 December 2026: the first live case whose handbook clause the registrar checked failed with
        # FileNotFoundError: case_room.handbook_stems() reads evals/manifest.json, and the image copied no evals/.
        self.assertIn('(KIT / "evals" / "manifest.json")', read("commands", "case_room.py"))
        self.assertIn("COPY --chown=app:app evals/manifest.json ./evals/manifest.json",
                      read("services", "casework", "Dockerfile"))
        self.assertTrue((KIT / "evals" / "manifest.json").is_file())
        # The image lays commands/ beside evals/ as deploy/ does, so the KIT case_room.py computes is the image's root.
        self.assertIn("WORKDIR /app\n", read("services", "casework", "Dockerfile"))


# ================================================================== the chat image's pins
def _second_process(db_path: str, case_id: str) -> None:
    """A second process: a fresh graph on the SQLite file the first wrote, the payroll approver's pause read back, and
    the case resumed with Command(resume=...) and handed over. Prints one JSON line."""
    warnings.filterwarnings("ignore")
    logging.disable(logging.CRITICAL)
    from langgraph.types import Command
    case = copy.deepcopy(cr.case_by_id(case_id))
    with ExitStack() as stack:
        graph = cr.build("swarm", checkpointer=case_board.checkpointer(db_path, stack))
        config = case_board.config(case["tenant"], case["id"], "swarm")
        before = graph.get_state(config)
        ctx = {"llm": cr.scripted(case), "treasurer": cr.Treasurer(), "calls": []}
        out = graph.invoke(Command(resume=case["seats"]["sign_off"][0]), config, context=ctx)
    print(json.dumps({"next_before": list(before.next), "seat": [i.value.get("seat") for i in before.interrupts],
                      "status": out.get("status"), "signed_by": (out.get("handover") or {}).get("signed_by"),
                      "key": (out.get("handover") or {}).get("key"), "model_calls": len(ctx["calls"])}))


class _Pinned(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        warnings.filterwarnings("ignore")
        logging.disable(logging.CRITICAL)
        cls.lane = cr.offline_corpus()            # one offline lane for the class, as test_case_room.py holds it
        cls.lane.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.lane.__exit__(None, None, None)
        logging.disable(logging.NOTSET)


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheBoardOnDisk(_Pinned):
    def test_the_saver_for_each_kind_of_url(self):
        from langgraph.checkpoint.memory import InMemorySaver
        from langgraph.checkpoint.postgres import PostgresSaver
        from langgraph.checkpoint.sqlite import SqliteSaver
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            self.assertIsInstance(case_board.checkpointer(), InMemorySaver)
            self.assertIsInstance(case_board.checkpointer("memory"), InMemorySaver)
            path = os.path.join(d, "boards", "board.db")
            self.assertIsInstance(case_board.checkpointer(path, stack), SqliteSaver)
            self.assertTrue(os.path.exists(path))
            # A Postgres URL is the chat service's saver on its pool; nothing listens here, and the pool is closed
            # with the stack before it ever connects.
            pg = case_board.checkpointer("postgresql://chat:PASSWORD@127.0.0.1:9/documind?connect_timeout=1", stack)
            self.assertIsInstance(pg, PostgresSaver)
            self.assertEqual(pg.conn.kwargs, {"autocommit": True, "prepare_threshold": 0,
                                              "row_factory": pg.conn.kwargs["row_factory"]})
            self.assertEqual(pg.conn.kwargs["row_factory"].__name__, "dict_row")
            with self.assertRaises(ValueError):
                case_board.checkpointer("mysql://x/y")

    def test_a_second_process_resumes_the_case_from_the_sqlite_file(self):
        case = copy.deepcopy(BASE)
        with tempfile.TemporaryDirectory() as d:
            db_path = os.path.join(d, "board.db")
            with ExitStack() as stack:
                graph = cr.build("swarm", checkpointer=case_board.checkpointer(db_path, stack))
                config = case_board.config(case["tenant"], case["id"], "swarm")
                ctx = {"llm": cr.scripted(case), "treasurer": cr.Treasurer(), "calls": []}
                out = graph.invoke({"case": case, "arm": "swarm"}, config, context=ctx)
                self.assertEqual(out["__interrupt__"][0].value["seat"], "payroll_approver")
                self.assertEqual(tuple(graph.get_state(config).next), ("sign_off",))
                self.assertEqual(len(ctx["calls"]), 16)          # the final wages, the gratuity due, the Advocate
            p = subprocess.run([sys.executable, str(Path(__file__).resolve()), "resume", db_path, case["id"]],
                               cwd=str(KIT), capture_output=True, text=True, encoding="utf-8", timeout=600)
            self.assertEqual(p.returncode, 0, p.stderr[-3000:])
            child = json.loads(p.stdout.strip().splitlines()[-1])
            self.assertEqual({k: child[k] for k in ("next_before", "seat", "status", "signed_by", "model_calls")},
                             {"next_before": ["sign_off"], "seat": ["payroll_approver"], "status": "handed_over",
                              "signed_by": "payroll2@acme.example", "model_calls": 0})
            self.assertRegex(child["key"], r"^[0-9a-f]{32}$")
            with ExitStack() as stack:                            # this process reads what the other wrote
                graph = cr.build("swarm", checkpointer=case_board.checkpointer(db_path, stack))
                state = graph.get_state(case_board.config(case["tenant"], case["id"], "swarm"))
                self.assertEqual((tuple(state.next), state.values["status"], state.values["handover"]["key"]),
                                 ((), "handed_over", child["key"]))


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheWorkerOnTheGraph(_Pinned):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.stack = ExitStack()
        self.addCleanup(self.dir.cleanup)
        self.addCleanup(self.stack.close)
        self.db, self.clock = store.LocalStore(), Clock()
        self.board = case_board.Board(case_board.checkpointer(os.path.join(self.dir.name, "board.db"), self.stack),
                                      corpus=False)
        self.db.collection(worker.CASE_FILES).document(CASE).set(the_case())
        self.db.collection(worker.QUEUE).document(CASE).set({"case_id": CASE, "tenant": "acme"})
        self.switch("on")
        self.deps = worker.Deps(self.db, self.board, worker.Settings(self.db, ttl_s=0), self.clock)
        for p in (patch.object(worker.log, "info", lambda *a: None),
                  patch.object(worker.log, "warning", lambda *a: None)):
            p.start()
            self.addCleanup(p.stop)

    def switch(self, mode: str):
        self.db.collection(worker.SETTINGS).document("acme").set({"casework": mode})

    def deliver(self, action: str):
        return worker.handle(envelope({"tenant": "acme", "case_id": CASE, "action": action}), self.deps, PROJECT)

    def payroll(self) -> list[dict]:
        return [d for p, d in self.db.docs.items() if p.startswith("cases/") and d.get("source") == "casework"]

    def queue_view(self) -> dict:
        return self.db.doc(f"{worker.QUEUE}/{CASE}")["casework"]

    def answer(self):
        self.db.collection(worker.CASE_FILES).document(CASE).update({"seats": BASE["seats"]})

    def test_a_case_the_desk_starts_and_signs_on_the_case_room_itself(self):
        import casework_desk
        self.db.docs.pop(f"{worker.CASE_FILES}/{CASE}")
        desk_case(self.db)
        topic, facts = Topic(), {**{k: v for k, v in BASE["facts"].items() if k != "proposed"}, "proposed": []}
        with patch.object(cases, "_fs", lambda: LOCAL_FS), patch.object(cases, "_flush", lambda db, cid: None), \
                patch.object(casework_desk.log, "info", lambda *a: None):
            casework_desk.start(self.db, "acme", PAY1, ["payroll"], CASE, facts, ON, now=T0, session=topic)
            # The scripted model plays a case by its fixture's lines; the Case Room itself never reads them.
            self.db.collection(worker.CASE_FILES).document(CASE).update({"lines": BASE["lines"]})
            status, row = topic.push(self.deps)
            self.assertEqual((status, row["outcome"], row["stage"]), (204, "waiting", "awaiting_sign_off"))
            seat = casework_desk.view(self.db, "acme", PAY2, ["payroll"], CASE, ON)["seat"]
            self.assertIn("Rs 2,40,000", seat["statement"])                     # the statement, for the signer alone
            self.assertNotIn("2,40,000", json.dumps(self.queue_view(), default=str))
            casework_desk.sign(self.db, "acme", PAY2, ["payroll"], CASE, "approve", "", [], ON, now=T0, session=topic)
            status, row = topic.push(self.deps)
            self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over", "handed_over"))
        [pay] = self.payroll()
        self.assertEqual(pay["settlement"]["signed_by"], PAY2)
        decided = self.board.state("acme", CASE)["values"]["decisions"]
        self.assertEqual([(d["seat"], d["email"], d["accepted"]) for d in decided], [("payroll_approver", PAY2, True)])

    def test_a_proposal_from_the_desk_goes_to_the_person_who_decides_it(self):
        import casework_desk
        recovery = cr.case_by_id("ff-acme-notice-pay-recovery")
        self.db.docs.pop(f"{worker.CASE_FILES}/{CASE}")
        desk_case(self.db)
        facts = casework_desk.facts_of({k: v for k, v in recovery["facts"].items() if k != "proposed"},
                                       [{"kind": "deduction", "head": "notice_pay", "amount": 24000}])
        self.assertEqual(facts, recovery["facts"])                # the case set's own case, as the Desk records it
        topic, blocking = Topic(), "advocate:deductions_cap_fifty_per_cent"
        with patch.object(cases, "_fs", lambda: LOCAL_FS), patch.object(cases, "_flush", lambda db, cid: None), \
                patch.object(casework_desk.log, "info", lambda *a: None):
            casework_desk.start(self.db, "acme", PAY1, ["payroll"], CASE, facts, ON, now=T0, session=topic)
            self.db.collection(worker.CASE_FILES).document(CASE).update({"lines": recovery["lines"]})   # the script's
            status, row = topic.push(self.deps)
            self.assertEqual((status, row["outcome"], row["stage"]), (204, "waiting", "awaiting_sign_off"))
            seat = casework_desk.view(self.db, "acme", PAY2, ["payroll"], CASE, ON)["seat"]
            self.assertEqual(([b["id"] for b in seat["blocking"]], seat["tracks"]["dispute"]),
                             ([blocking], ["notice_pay_recovery"]))   # the cap blocks; the recovery is a person's
            self.assertNotIn("24,000", seat["statement"])           # a proposal's amount is never written in it
            with self.assertRaises(cases.CaseError) as unacknowledged:
                casework_desk.sign(self.db, "acme", PAY2, ["payroll"], CASE, "approve", "", [], ON, session=topic)
            self.assertEqual(unacknowledged.exception.status, 422)
            casework_desk.sign(self.db, "acme", PAY2, ["payroll"], CASE, "approve", "", [blocking], ON, now=T0,
                               session=topic)
            status, row = topic.push(self.deps)
            self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over", "handed_over"))
        [pay] = self.payroll()
        self.assertEqual((pay["settlement"]["pay_now"], pay["settlement"]["dispute"]),
                         (["leave_encashed", "wages_due"], ["notice_pay_recovery"]))   # the wages paid, nothing taken

    def test_a_fact_the_desk_gives_lets_the_case_go_on(self):
        import casework_desk
        self.db.docs.pop(f"{worker.CASE_FILES}/{CASE}")
        desk_case(self.db)
        missing = {**copy.deepcopy(cr.case_by_id("ff-acme-missing-wage")), "id": CASE, "seats": {"sign_off": []}}
        self.db.collection(worker.CASE_FILES).document(CASE).set(missing)          # an operator opened it so
        self.assertEqual(self.deliver("open")[1]["stage"], "needs_fact")
        topic = Topic()
        with patch.object(cases, "_fs", lambda: LOCAL_FS), patch.object(cases, "_flush", lambda db, cid: None), \
                patch.object(casework_desk.log, "info", lambda *a: None):
            self.assertEqual(casework_desk.view(self.db, "acme", PAY1, ["payroll"], CASE, ON)["asked"],
                             ["monthly_wage"])
            casework_desk.supply(self.db, "acme", PAY1, ["payroll"], CASE, {"monthly_wage": 52000}, ON, now=T0,
                                 session=topic)
            self.db.collection(worker.CASE_FILES).document(CASE).update({"lines": BASE["lines"]})   # the script's
            status, row = topic.push(self.deps)
            self.assertEqual((status, row["outcome"], row["stage"]), (204, "waiting", "awaiting_sign_off"))
            seat = casework_desk.view(self.db, "acme", PAY2, ["payroll"], CASE, ON)["seat"]
            self.assertIn("Rs 2,40,000", seat["statement"])                       # the gratuity, on the wage given
        v = self.board.state("acme", CASE)["values"]
        self.assertEqual((v["supplied"], v["case"]["facts"]["monthly_wage"]), (1, 52000))

    def test_a_ruling_after_the_hand_over_holds_no_clock(self):
        # 10 December 2026: a case with a contested point waited at the legal reviewer's seat after its sign-off,
        # reported awaiting_sign_off and wrote no payroll case, so the wages waited on a ruling.
        case = {**copy.deepcopy(cr.case_by_id("ff-acme-under-five-years")), "id": CASE}
        files = self.db.collection(worker.CASE_FILES).document(CASE)
        files.set({**case, "seats": {"sign_off": []}})
        self.assertEqual(self.deliver("open")[1]["stage"], "awaiting_sign_off")
        asked = self.db.doc(f"{worker.CASE_FILES}/{CASE}")["asks"]["sign_off"]
        self.assertEqual((asked["seat"], asked["used"], asked["request"]["seat"]),
                         ("payroll_approver", 0, "payroll_approver"))
        self.assertTrue(asked["request"]["statement"].startswith("Full and final settlement statement."))
        files.update({"seats": {"sign_off": case["seats"]["sign_off"]}})          # the sign-off, and no ruling yet
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over", "awaiting_ruling"))
        [pay] = self.payroll()
        self.assertEqual(pay["settlement"]["dispute"], ["gratuity_deemed_fifth_year"])
        legal = self.db.doc(f"{worker.CASE_FILES}/{CASE}")["asks"]["legal"]
        self.assertEqual((legal["seat"], legal["request"]["point"]), ("legal_reviewer", "gratuity_deemed_fifth_year"))
        files.update({"seats": case["seats"]})                                     # the legal reviewer rules
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over_before", "handed_over"))
        self.assertEqual((len(self.payroll()), self.db.doc(f"{worker.CASE_FILES}/{CASE}")["asks"]), (1, {}))
        decided = self.board.state("acme", CASE)["values"]["interpretations"]
        self.assertEqual([(e["point"], e["status"]) for e in decided], [("gratuity_deemed_fifth_year", "decided")])

    def test_a_ruling_from_the_desk_on_the_case_room_itself(self):
        # The legal reviewer's answer from the Desk, checked by the chat service and then by the board itself: the
        # ruling replaces the Bench's proposal, its decider named.
        import casework_desk
        case = {**copy.deepcopy(cr.case_by_id("ff-acme-under-five-years")), "id": CASE}
        desk_case(self.db)
        self.db.collection(worker.CASE_FILES).document(CASE).set({**case, "seats": {"sign_off": case["seats"]["sign_off"]}})
        self.deliver("open")
        status, row = self.deliver("resume")                          # the fixture's sign-off: handed over
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over", "awaiting_ruling"))
        asked = self.db.doc(f"{worker.CASE_FILES}/{CASE}")["asks"]["legal"]["request"]
        self.assertEqual([c["id"] for c in asked["candidates"]], ["deemed", "five_completed"])
        topic = Topic()
        with patch.object(cases, "_fs", lambda: LOCAL_FS), patch.object(cases, "_flush", lambda db, cid: None), \
                patch.object(casework_desk.log, "info", lambda *a: None):
            with self.assertRaises(cases.CaseError) as refused:     # no reason: refused here, by the board's own rule
                casework_desk.rule(self.db, "acme", GRC, ["grc_member"], CASE, asked["point"], "deemed", " ", ON,
                                   session=topic)
            self.assertEqual((refused.exception.status, refused.exception.detail),
                             (422, "a legal decision gives its reason"))
            casework_desk.rule(self.db, "acme", GRC, ["grc_member"], CASE, asked["point"], "deemed",
                               "the fifth year is deemed from the days worked", ON, now=T0, session=topic)
            status, row = topic.push(self.deps)
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "handed_over_before", "handed_over"))
        values = self.board.state("acme", CASE)["values"]
        self.assertEqual([(e["point"], e["status"], e["decider"], e["decided"]) for e in values["interpretations"]],
                         [("gratuity_deemed_fifth_year", "decided", GRC, "deemed")])
        self.assertEqual([(d["seat"], d["email"], d["accepted"]) for d in values["decisions"]][-1:],
                         [("legal_reviewer", GRC, True)])
        self.assertEqual((len(self.payroll()), self.db.doc(f"{worker.CASE_FILES}/{CASE}")["asks"]), (1, {}))

    def test_open_then_resume_hands_over_once(self):
        self.db.collection(worker.CASE_FILES).document(CASE).update({"seats": {"sign_off": []}})
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], row["calls"]), (204, "waiting", 16))
        view = self.queue_view()
        self.assertEqual((view["stage"], view["status"]), ("awaiting_sign_off", "audited"))
        self.assertEqual(view["progress"], {"finds": [4, 4], "lines": [6, 6], "clocks": 2, "points": 0, "findings": 0,
                                            "decisions": 0, "refused_writes": 0})
        self.answer()
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"], row["calls"]), (204, "handed_over", 0))
        [pay] = self.payroll()
        self.assertEqual(pay["due_at"], datetime(2026, 12, 8, 23, 59, 59, tzinfo=cases.IST))
        self.assertIn("Rs 2,40,000", pay["settlement"]["statement"])
        self.assertEqual((pay["settlement"]["signed_by"], pay["settlement"]["pay_now"]),
                         ("payroll2@acme.example", ["leave_encashed", "wages_due"]))
        self.assertEqual(self.deliver("resume")[1]["outcome"], "done")
        self.assertEqual(len(self.payroll()), 1)
        self.assertEqual(self.queue_view()["cost"]["calls"], 16)

    def test_a_case_waiting_for_a_fact_goes_on_once_it_is_supplied(self):
        missing = {**copy.deepcopy(cr.case_by_id("ff-acme-missing-wage")), "id": CASE, "seats": {"sign_off": []}}
        files = self.db.collection(worker.CASE_FILES).document(CASE)
        files.set(missing)
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "needs_fact", "needs_fact"))
        self.assertEqual(self.queue_view()["stage"], "needs_fact")
        lease = self.db.doc(f"{leases.COLLECTION}/{case_board.case_key('acme', CASE)}")
        self.assertEqual(lease["state"], "idle")                          # waits for the fact: not done
        self.assertEqual(self.deliver("open")[1]["outcome"], "skipped")
        self.assertEqual(self.deliver("resume")[1]["outcome"], "waiting")  # nothing supplied yet
        files.update({"facts": {**missing["facts"], "monthly_wage": 52000, "leave_balance": 10}})
        self.assertEqual(self.deliver("resume")[1]["outcome"], "refused_facts")     # a correction: a new case
        files.update({"facts": {**missing["facts"], "monthly_wage": 52000}, "lines": BASE["lines"]})
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"], row["stage"]), (204, "waiting", "awaiting_sign_off"))
        self.assertGreater(row["calls"], 0)
        self.assertEqual(self.queue_view()["progress"]["lines"], [6, 6])
        self.answer()
        self.assertEqual(self.deliver("resume")[1]["outcome"], "handed_over")
        [pay] = self.payroll()
        self.assertIn("Rs 2,40,000", pay["settlement"]["statement"])

    def test_shadow_runs_the_case_and_hands_nothing_over(self):
        self.switch("shadow")
        self.deliver("open")
        self.answer()
        self.assertEqual(self.deliver("resume")[1]["outcome"], "shadow")
        self.assertEqual(self.payroll(), [])
        self.assertEqual(self.board.state("acme", CASE)["values"]["status"], "handed_over")   # the board ran it all

    def test_the_switch_off_mid_run_drains_and_a_resume_goes_on(self):
        reads = []
        real = self.deps.settings

        def turns_off(tenant):
            reads.append(tenant)
            return {"casework": "off"} if len(reads) > 2 else real(tenant)
        self.deps.settings = turns_off
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"]), (204, "drained"))
        state = self.board.state("acme", CASE)
        self.assertTrue(state["next"])
        self.assertFalse(state["waiting"])
        self.deps.settings = real
        status, row = self.deliver("resume")
        self.assertEqual((status, row["outcome"]), (204, "waiting"))
        self.assertEqual(self.board.state("acme", CASE)["next"], ["sign_off"])

    def test_a_drain_asked_mid_run(self):
        real = self.board.run

        def run(case, context, how="start", value=None, on_step=None):
            def step(values, nodes):
                if "lead" in nodes:
                    worker.work({"tenant": "acme", "case_id": CASE, "action": "drain"}, self.deps)
                return on_step(values, nodes)
            return real(case, context, how, value, on_step=step)
        with patch.object(self.board, "run", run):
            status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"]), (204, "drained"))
        self.assertEqual(self.queue_view()["stop"], worker.ASKED)
        self.assertEqual(self.deliver("resume")[1]["outcome"], "waiting")

    def test_a_delivery_out_of_time_answers_503_and_the_next_goes_on(self):
        with patch.object(worker, "WORK_BUDGET_S", 0):
            status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"]), (503, "continues"))
        calls = row["calls"]
        status, row = self.deliver("open")
        self.assertEqual((status, row["outcome"]), (204, "waiting"))
        self.assertEqual(calls + row["calls"], 16)                       # nothing run twice
        lease = self.db.doc(f"{leases.COLLECTION}/{case_board.case_key('acme', CASE)}")
        self.assertEqual((lease["spent"]["calls"], lease["attempts"]), (16, 2))

    def test_a_delivery_is_one_trace_of_its_steps_with_no_content(self):
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
        exporter = InMemorySpanExporter()
        provider = trace.get_tracer_provider()
        if not isinstance(provider, TracerProvider):
            provider = TracerProvider()
            trace.set_tracer_provider(provider)
        provider.add_span_processor(SimpleSpanProcessor(exporter))
        self.db.collection(worker.CASE_FILES).document(CASE).update({"seats": {"sign_off": []}})
        self.deliver("open")
        spans = exporter.get_finished_spans()
        roots = [s for s in spans if s.parent is None]
        self.assertEqual([s.name for s in roots], ["case_room.delivery"])
        self.assertTrue({"case_room.open_case", "case_room.lead", "case_room.scout", "case_room.reckon",
                         "case_room.sign_off"} <= {s.name for s in spans})
        self.assertEqual({s.context.trace_id for s in spans}, {roots[0].context.trace_id})     # one trace a delivery
        self.assertEqual((roots[0].attributes["casework.action"], roots[0].attributes["case_room.model_calls"]),
                         ("open", 16))
        allowed = {"case_room.arm", "case_room.step", "case_room.role", "case_room.model_calls", "case_room.inr",
                   "casework.action", "case_room.paused"}
        self.assertTrue(all(set(s.attributes) <= allowed for s in spans))       # no fact, note, figure or name
        # the delivery ends waiting at the sign-off: the pause is no error, and no span holds an exception (10 December
        # 2026: a lane's sign-off span was an ERROR whose exception held the statement and its figures)
        self.assertEqual([s.attributes.get("case_room.paused") for s in spans if s.name == "case_room.sign_off"], [True])
        self.assertEqual([s.name for s in spans if s.events or s.status.status_code == trace.StatusCode.ERROR], [])

    def test_the_tracer_sends_to_cloud_trace_or_is_a_missing_span(self):
        import types
        from opentelemetry import trace
        from opentelemetry.sdk.trace.export import SpanExportResult
        spec = importlib.util.spec_from_file_location("casework_main_trace", KIT / "services" / "casework" / "main.py")
        main = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(main)
        made = []

        class CloudTraceSpanExporter:              # stands in for Cloud Trace's exporter: the project it was made for
            def __init__(self, project_id=None):
                made.append(project_id)

            def export(self, spans):
                return SpanExportResult.SUCCESS

            def force_flush(self, timeout_millis=30000):
                return True

            def shutdown(self):
                made.append("shut")

        stand_in = types.ModuleType("opentelemetry.exporter.cloud_trace")
        stand_in.CloudTraceSpanExporter = CloudTraceSpanExporter
        with patch.dict(sys.modules, {"opentelemetry.exporter.cloud_trace": stand_in}), \
                patch.object(trace, "set_tracer_provider", made.append):
            provider = main.tracing(PROJECT)
        self.assertEqual(made[:2], [PROJECT, provider])
        self.assertEqual(provider.resource.attributes["service.name"], "documind-casework")
        provider.shutdown()
        self.assertEqual(made[-1], "shut")                                      # the last batch sent at the end
        with patch.dict(sys.modules, {"opentelemetry.exporter.cloud_trace": None}), \
                patch.object(main.log, "warning") as warned:
            self.assertIsNone(main.tracing(PROJECT))                            # a missing span, never a crash
        self.assertIn('"event": "casework_trace_off"', warned.call_args[0][0])

    def test_the_apps_route(self):
        from fastapi.testclient import TestClient
        spec = importlib.util.spec_from_file_location("casework_main", KIT / "services" / "casework" / "main.py")
        main = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(main)
        client = TestClient(main.app)                 # not entered: no lifespan, so no Cloud SQL and no Firestore
        main.app.state.deps = self.deps
        with patch.object(main.worker, "PROJECT", PROJECT), patch.object(main, "SELF_URL", "https://casework"):
            self.assertEqual(main.expected_caller(),                # lower-cased, as the token's email is
                             f"documind-caseworkpush-sa@{PROJECT}.iam.gserviceaccount.com".lower())
            self.assertEqual(client.post("/work", content=b"{}").status_code, 401)       # no token: refused
            with patch.object(main.iap, "bearer_email", lambda headers, audience: "someone@example.com"):
                self.assertEqual(client.post("/work", content=b"{}").status_code, 401)   # not the push account
            handle = worker.handle
            with patch.object(main.iap, "bearer_email", lambda headers, audience: main.expected_caller()), \
                    patch.object(main.worker, "handle", lambda raw, deps: handle(raw, deps, PROJECT)):
                self.assertEqual(client.post("/work", content=envelope({"tenant": "acme", "case_id": CASE,
                                                                        "action": "drain"})).status_code, 204)
                self.assertEqual(client.post("/work", content=envelope({"tenant": "acme", "case_id": CASE,
                                                                        "action": "open"}, "projects/x/subscriptions/y")
                                             ).status_code, 401)
        self.assertEqual(client.get("/health").json()["arm"], "swarm")


if __name__ == "__main__":
    if sys.argv[1:2] == ["resume"]:
        _second_process(*sys.argv[2:4])
    else:
        unittest.main()
