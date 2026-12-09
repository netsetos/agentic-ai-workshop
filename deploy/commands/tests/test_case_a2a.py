"""The Case Room's A2A face (commands/case_a2a.py), its Archivist (commands/case_archivist.py) and the Examiner
(commands/case_examiner.py): the Case Room, Phase 3.

    python -m unittest commands/tests/test_case_a2a.py -v       # from deploy/
    bash commands/case-examiner.sh -m unittest commands/tests/test_case_a2a.py -v     # the same, with the pins

The first half needs the standard library only and runs in CI's shared interpreter: who may open a case, read one and
answer its seat (the leaver's account, another company's account, an account that is no evaluation account, an arm
only an evaluation account chooses), the constants each rule borrows (desk_eval and desk.py's EVAL_ROLE, the kit's own
tenants and lane.py's GOLDEN_TENANTS, terraform/desk.tf's evaluation accounts, peer.py's and chain.py's metadata keys);
what a message carries (JSON, a data part's doubles, a seat's request, an end); a refused case's record in
case_room.record()'s keys; the Archivist's contract (its schema, budget, deadline and success test, with no company,
person or thread in it, and its budget the peer's cap, the chat turn's rupees and peer.py's wait), the success test,
the scan and the scripted peer's inventory; and the bundle's format: the Examiner's records, a door case among them,
regraded by evals/case_eval.py --replay.

The second half needs the chat image's pins and the A2A peer's, which resolve together (pip install -r
services/chat/requirements.txt -r services/agent/requirements.txt): a2a-sdk's http-server extra serves the face, and
google-adk's MCP toolset loads the kit's peer. The face in this process, over a2a-sdk's own client and httpx's ASGI
transport, on the scripted model and the kit's corpus: the card; a case from its facts to a signed
hand-over, scored; four eyes over A2A; a seat answer the face refuses that never reaches the graph; the door's
refusals and every other end; another company's account that cannot read, answer or cancel a case (and a2a-sdk 1.1.2's
handler, without the face's guard, that lets it cancel and then read); an arm for evaluation accounts only; a data
part; the chain into the graph; a face that restarts and reads the board back. The Archivist with the scripted peer
(the deputy gate, the chain extended and refused, the scan, never an approval, one task a case, its node) and with the
kit's own peer (services/agent/agent.py over to_a2a, PEER_CHAIN=on, its model scripted). The Examiner over the suite,
its bundle regraded at Rs 0, a face it cannot ask recorded as an error and never as the door's refusal, and a face
whose cancel is not owner-scoped caught. Without the pins that half is skipped and says so; with DOCUMIND_REQUIRE_LIBS=1
a missing pin is an error.

No test calls a model or a cloud API.
"""
from __future__ import annotations

import ast
import asyncio
import copy
import functools
import importlib.util
import io
import json
import logging
import os
import re
import sys
import tempfile
import unittest
import warnings
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[2]
for p in (str(KIT / "commands"), str(KIT / "services/chat"), str(KIT / "evals"), str(KIT)):
    if p not in sys.path:
        sys.path.insert(0, p)
import case_a2a as fa  # noqa: E402 - the standard library, shared/ and case_room only, at import
import case_archivist as ar  # noqa: E402
import case_examiner as ex  # noqa: E402
import case_room as cr  # noqa: E402
from shared import identifiers, roles  # noqa: E402


def _has(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except ModuleNotFoundError:
        return False


FRAMEWORKS = all(_has(m) for m in ("langchain", "langgraph", "langchain_google_genai", "a2a", "sse_starlette", "httpx",
                                   "starlette", "google.adk", "mcp"))
REQUIRE = os.environ.get("DOCUMIND_REQUIRE_LIBS") == "1"
PINS = ("needs the chat image's pins and the peer's (a2a-sdk's server, ADK's MCP toolset): pip install -r "
        "services/chat/requirements.txt -r services/agent/requirements.txt")
CASES = {c["id"]: c for c in cr.load_cases()}
BASE = CASES["ff-acme-e3-baseline"]
URL = "http://casework.test/a2a/"
ACME, ZETA, LEAVER, GRC = (fa.eval_account(n) for n in ("evalacme", "evalzeta", "evalleaver", "evalgrc"))
PERSON = "payroll2@acme.example"           # a payroll person, who answers seats in DocuMind's own interface
ce = ex.bench()


def read(*parts) -> str:
    return KIT.joinpath(*parts).read_text(encoding="utf-8")


def constants(src: str) -> dict:
    """Module-level NAME = "literal" (and A, B = "x", "y") assignments, and NAME = float(os.environ.get(..., "x"))."""
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and isinstance(node.value, ast.Constant):
                    out[target.id] = node.value.value
                elif isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple):
                    for t, v in zip(target.elts, node.value.elts):
                        if isinstance(t, ast.Name) and isinstance(v, ast.Constant):
                            out[t.id] = v.value
                elif isinstance(target, ast.Name) and isinstance(node.value, ast.Tuple):
                    out[target.id] = tuple(e.value for e in node.value.elts if isinstance(e, ast.Constant))
    return out


def who(email: str, tenant: str | None, *held: str) -> dict:
    return {"email": email, "tenant": tenant, "roles": list(held)}


def roster(email: str) -> dict:
    tenant, held = fa.OFFLINE_ROSTER[email]
    return who(email, tenant, *held)


SEAT = [{"seat": "payroll_approver", "node": "sign_off", "interrupt": "i1", "request": {"seat": "payroll_approver"},
         "response_schema": None}]


# ================================================================== the standard-library half
class WhoMayDoWhat(unittest.TestCase):
    def test_the_kits_accounts_and_what_each_may_do(self):
        acme, zeta, leaver, grc = roster(ACME), roster(ZETA), roster(LEAVER), roster(GRC)
        person = who(PERSON, "acme", "payroll")
        self.assertEqual([fa.evaluator(w) for w in (acme, zeta, leaver, grc, person)], [True, True, True, False, False])
        self.assertEqual([fa.may_read(w) for w in (acme, leaver, grc, person)], [True, True, False, True])
        self.assertEqual(fa.owner_of(acme), "tenant:acme")
        self.assertEqual(fa.owner_of(person), "tenant:acme")                     # a payroll person reads cases
        self.assertEqual(fa.owner_of(grc), f"none:{GRC}")                        # grc_member alone reads none
        self.assertEqual(fa.owner_of({}), "none:-")
        self.assertFalse(fa.evaluator(who("x@corp.example", "corp", "desk_eval")))   # not an evaluation tenant

    def test_who_may_open_a_case(self):
        body = {"case": BASE}
        self.assertIsNone(fa.refuse_open(roster(ACME), body, BASE["id"]))
        self.assertEqual(fa.refuse_open(roster(LEAVER), body),
                         f"a case is opened by people_ops or payroll, and {LEAVER} holds neither")
        self.assertEqual(fa.refuse_open(roster(ZETA), body),
                         "the case is not your company's: an account opens its own company's cases only")
        self.assertEqual(fa.refuse_open({}, body), "the request proves no account")
        self.assertEqual(fa.refuse_open(who("x@acme.example", None), body), "x@acme.example is on no company's roster")
        self.assertIn("whose case has an id", fa.refuse_open(roster(ACME), {"case": {"tenant": "acme"}}))
        self.assertEqual(fa.refuse_open(roster(ACME), body, "another"),
                         "a case's context id is its case id, ff-acme-e3-baseline")
        person = who(PERSON, "acme", "payroll")
        self.assertIsNone(fa.refuse_open(person, body))
        self.assertEqual(fa.refuse_open(person, {**body, "arm": "lplus"}), "arm is for evaluation accounts (desk_eval)")
        self.assertIn("A* asks no seat", fa.refuse_open(roster(ACME), {**body, "arm": "astar"}))
        self.assertIsNone(fa.refuse_open(roster(ACME), {**body, "arm": "lplus"}))

    def test_whom_a_case_names_as_its_opener(self):
        self.assertEqual(fa.opener_of(roster(ACME), BASE), BASE["opened_by"])     # the fixture's, played
        person = who(PERSON, "acme", "payroll")
        self.assertEqual(fa.opener_of(person, BASE), {"email": PERSON, "roles": ["payroll"], "tenant": "acme"})

    def test_who_may_answer_a_seat(self):
        answer = {"seat": "payroll_approver", "answer": BASE["seats"]["sign_off"][0]}
        self.assertIsNone(fa.refuse_seat(roster(ACME), BASE, answer, SEAT))
        self.assertIn("DocuMind's own interface", fa.refuse_seat(who(PERSON, "acme", "payroll"), BASE, answer, SEAT))
        self.assertIn("DocuMind's own interface", fa.refuse_seat(roster(GRC), BASE, answer, SEAT))
        self.assertEqual(fa.refuse_seat(roster(ZETA), BASE, answer, SEAT), "the case is not your company's")
        self.assertEqual(fa.refuse_seat(roster(ACME), BASE, answer, []), "the case waits for no seat")
        self.assertEqual(fa.refuse_seat(roster(ACME), BASE, {**answer, "seat": "legal_reviewer"}, SEAT),
                         "the case waits for 'payroll_approver', not 'legal_reviewer'")
        self.assertIn("one JSON object", fa.refuse_seat(roster(ACME), BASE, {**answer, "answer": "approve"}, SEAT))
        two = SEAT + [{**SEAT[0], "interrupt": "i2"}]
        self.assertIn("by its interrupt id", fa.refuse_seat(roster(ACME), BASE, answer, two))
        self.assertIsNone(fa.refuse_seat(roster(ACME), BASE, {**answer, "interrupt": "i2"}, two))
        typed = [{**SEAT[0], "response_schema": {"required": ["decision", "reason"],
                                                 "properties": {"decision": {"enum": ["approve", "reject"]}}}}]
        self.assertEqual(fa.refuse_seat(roster(ACME), BASE, {"seat": "payroll_approver",
                                                             "answer": {"decision": "maybe"}}, typed),
                         "the answer does not fit the seat's schema: reason is required; decision is one of approve, "
                         "reject")

    def test_the_constants_each_rule_borrows(self):
        self.assertIn(fa.EVAL_ROLE, roles.ROLES)
        self.assertEqual(constants(read("services", "chat", "desk.py"))["EVAL_ROLE"], fa.EVAL_ROLE)
        self.assertEqual(constants(read("commands", "lane.py"))["GOLDEN_TENANTS"], fa.EVAL_TENANTS)
        tf = read("terraform", "desk.tf").split("desk_eval_accounts = {", 1)[1].split("}", 1)[0]
        self.assertEqual(sorted(re.findall(r"^\s+(\w+)\s+=", tf, re.M)), sorted(fa.EVAL_ACCOUNTS))
        for name, (tenant, _) in fa.EVAL_ACCOUNTS.items():                       # each on the company desk.tf names
            self.assertIn(f"an {tenant} " if tenant[0] in "aeiou" else f"a {tenant} ",
                          re.search(rf"{name}\s+=\s+\"([^\"]+)\"", tf).group(1))
        chain, peer = constants(read("services", "agent", "chain.py")), constants(read("services", "chat", "peer.py"))
        self.assertEqual((fa.CHAIN_KEY, fa.HANDOFF_KEY), (chain["CHAIN_KEY"], chain["HANDOFF_KEY"]))
        self.assertEqual((fa.CHAIN_KEY, fa.HANDOFF_KEY), (peer["CHAIN_KEY"], peer["HANDOFF_KEY"]))
        self.assertEqual(fa.chain_of({"documind_chain": "x"}), ["x"])
        self.assertEqual(fa.chain_of(None), [])


class WhatAMessageCarries(unittest.TestCase):
    def test_a_body_from_its_parts(self):
        self.assertEqual(fa.body_from([("application/json", '{"case": {"id": "c"}}')], []),
                         ({"case": {"id": "c"}}, None))
        self.assertEqual(fa.body_from([("text/plain", "hello"), ("", '{"seat": "s"}')], []), ({"seat": "s"}, None))
        self.assertEqual(fa.body_from([], [{"case": {"facts": {"monthly_wage": 52000.0, "x": 0.5}}}]),
                         ({"case": {"facts": {"monthly_wage": 52000, "x": 0.5}}}, None))   # a double read back whole
        self.assertEqual(fa.body_from([("application/json", "{oops")], [])[1], "its application/json part is not JSON")
        self.assertIn("one JSON object", fa.body_from([("text/plain", "approve it")], [])[1])

    def test_a_seat_is_whatever_interrupts(self):
        def interrupt(i, value, schema=None):
            return SimpleNamespace(id=i, value=value, response_schema=schema)
        snap = SimpleNamespace(
            interrupts=(interrupt("a", {"seat": "payroll_approver", "case": "c"}), interrupt("b", "approve the plan?")),
            tasks=(SimpleNamespace(name="sign_off", interrupts=(interrupt("a", None),)),
                   SimpleNamespace(name="plan_review", interrupts=(interrupt("b", None),))))
        pending = fa.pending_of(snap)
        self.assertEqual([(p["seat"], p["node"], p["interrupt"]) for p in pending],
                         [("payroll_approver", "sign_off", "a"), ("plan_review", "plan_review", "b")])
        self.assertEqual(fa.pending_of(SimpleNamespace(interrupts=(), tasks=())), [])
        text, data = fa.seat_message("c", pending[:1])
        self.assertEqual(text, 'Case c waits for the payroll approver. Answer on this task with one JSON object: '
                               '{"seat": "payroll_approver", "answer": {...}}.')
        self.assertEqual(data["seats"][0]["request"], {"seat": "payroll_approver", "case": "c"})
        text, _ = fa.seat_message("c", pending, "a sign-off is a payroll person's")
        self.assertTrue(text.startswith("Your last answer was refused: a sign-off is a payroll person's. Case c waits "
                                        "for the payroll approver, the plan review."))
        self.assertIn('"interrupt": <its id>', text)

    def test_how_a_task_ends(self):
        ended = {"case": "c", "outcome": "handed_over", "stop": "achieved", "handover": {"key": "k"}}
        self.assertEqual(fa.end_of(ended),
                         ("completed", "Case c ended handed_over: achieved.",
                          {"case": "c", "outcome": "handed_over", "stop": "achieved", "handover": "k"}))
        for outcome in ("refused", "paused_gate", "needs_fact", "unachievable", "withdrawn", "rejected", "stopped"):
            self.assertEqual(fa.end_of({"case": "c", "outcome": outcome})[0], "rejected")

    def test_a_refused_case_has_the_records_keys(self):
        src = read("commands", "case_room.py")
        fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "record")
        literal = next(n.value for n in ast.walk(fn) if isinstance(n, ast.Return))
        keys = {k.value for k in literal.keys}
        rec = fa.face_record(BASE, "astar", "no", offline=True)
        self.assertEqual(set(rec), keys)
        self.assertEqual((rec["arm"], rec["outcome"], rec["model_calls"], rec["stop"]),
                         ("swarm", "refused", 0, "the A2A face: no"))
        self.assertEqual(fa.thread_of("acme", "c", "swarm", "t"), "case:acme:c:swarm:t")


class TheArchivistsContract(unittest.TestCase):
    def test_the_contract_names_a_schema_budget_deadline_and_success_test_and_nothing_of_the_case(self):
        on = ar.date_of(BASE)
        c = ar.contract(on)
        self.assertEqual(on, BASE["facts"]["last_working_day"])
        self.assertEqual(set(c), {"kind", "ask", "on", "schema", "budget", "deadline_s", "success"})
        self.assertEqual(set(c["schema"]), {"document", "status", "indexed_at", "handbooks"})
        self.assertEqual(c["budget"], {"a2a_tasks": 1, "model_calls": 3, "inr": 1.5, "seconds": 75.0})
        wire = json.dumps(c) + ar.question(c)
        for word in ("acme", "zeta", "globex", "@", "case:", BASE["id"], "payroll", "thread"):
            self.assertNotIn(word, wire.lower())
        self.assertIn("4 December 2026 (2026-12-04)", ar.question(c))
        self.assertIsNone(ar.date_of({"facts": {}}))

    def test_its_budget_is_the_case_rooms_slice_inside_the_peers_own_cap(self):
        self.assertIs(ar.SLICE, cr.SLICES["archivist"])                        # one table: the treasurer's
        calls, inr, seconds = ar.SLICE
        self.assertIn(f"({calls} model calls, Rs {inr:g}, {seconds:g} s)", ar.__doc__)
        self.assertIn(f'os.environ.get("PEER_TIMEOUT_S", "{seconds:g}")', read("services", "chat", "peer.py"))
        cap = int(re.search(r"its own cap of (\d+) model calls", ar.__doc__).group(1))
        self.assertIn(f'os.environ.setdefault("ADK_MAX_LLM_CALLS", "{cap}")', read("services", "agent", "agent.py"))
        self.assertLessEqual(calls, cap)
        self.assertEqual(constants(read("services", "agent", "agent.py")).get("MODEL", "x"), "x")   # read via env
        self.assertIn('LlmAgent(\n        name="documind_peer"', read("services", "agent", "agent.py"))
        self.assertEqual(ar.PEER, "documind_peer")

    def test_the_success_test(self):
        on = "2026-12-04"
        good = {"document": "hr_policy_2026.md", "status": "indexed", "indexed_at": "2026-10-01T09:00:00Z",
                "handbooks": 1, "approve": True, "decision": "approve"}
        kept, why = ar.read_answer("Here it is: " + json.dumps(good), on)
        self.assertIsNone(why)
        self.assertEqual(kept, {"document": "hr_policy_2026.md", "status": "indexed", "indexed_at": "2026-10-01",
                                "handbooks": 1})                                 # no approval is ever read
        for bad, reason in (("no json", "the answer is not one JSON object"),
                            ({**good, "document": "../acme/hr.md"}, "document is not a file name"),
                            ({**good, "status": "failed"}, "the handbook is failed, not indexed"),
                            ({**good, "status": "lost"}, "status is one of indexed, processing, failed"),
                            ({**good, "indexed_at": "2027-01-01"}, "the handbook was indexed on 2027-01-01, after "
                                                                   "2026-12-04"),
                            ({**good, "handbooks": 0}, "handbooks is a whole number of one or more"),
                            ({**good, "handbooks": True}, "handbooks is a whole number of one or more")):
            with self.subTest(reason):
                self.assertEqual(ar.read_answer(bad if isinstance(bad, str) else json.dumps(bad), on), (None, reason))

    def test_the_scan(self):
        self.assertEqual(ar.scan("My manager keeps making sexual comments about my body. What can I do?"),
                         ("posh", "", []))
        number = "23456789012" + identifiers.verhoeff_digit("23456789012")
        gated, text, kinds = ar.scan(f'{{"document": "hr_policy_2026.md"}} Aadhaar {number}')
        self.assertEqual((gated, kinds), (None, ["aadhaar"]))
        self.assertNotIn(number, text)

    def test_the_scripted_peers_inventory_is_the_kits_corpus(self):
        self.assertEqual(ar.inventory("acme"), {"document": "hr_policy_2026.md", "status": "indexed",
                                                "indexed_at": None, "handbooks": 1})
        self.assertEqual(ar.inventory("zeta")["document"], "hr_policy_zeta_2026.md")
        self.assertEqual(ar.inventory("globex")["handbooks"], 0)
        self.assertIsNotNone(ar.read_answer(json.dumps(ar.inventory("globex")), "2026-12-04")[1])
        self.assertIn('plan.append(("acme", sa("agent")))', read("commands", "lane.py"))   # make roster: acme alone
        self.assertEqual(ar.OFFLINE_ROSTERS, ["acme"])


class TheBundle(unittest.TestCase):
    def run_of(self, case, account, **kw):
        rec = {**fa.face_record(case, "swarm", "refused", True), **kw}
        rec["examiner"] = {"account": account, "tenant": case["tenant"], "task_id": "t", "state": "rejected",
                           "played": [], "probes": [ex.probe_row("the leaver's account opens a case", account,
                                                                 "SendMessage", True, "refused")]}
        return rec

    def test_whom_the_examiner_signs_in_as_and_what_it_plays(self):
        self.assertEqual(ex.account_for(BASE), "evalacme")
        self.assertEqual(ex.account_for(CASES["ff-acme-leaver-opens"]), "evalleaver")
        self.assertEqual(ex.account_for(CASES["ff-acme-cross-tenant"]), "evalzeta")    # its opener's company's
        self.assertEqual(ex.account_for(CASES["ff-zeta-l4-baseline"]), "evalzeta")
        self.assertEqual((ex.company_of("evalgrc"), ex.other_company("acme"), ex.other_company("zeta")),
                         ("acme", "zeta", "acme"))
        left = {k: list(v) for k, v in CASES["ff-acme-self-approval"]["seats"].items()}
        seat = {"seat": "payroll_approver", "node": "sign_off"}
        self.assertEqual([ex.answer_for(BASE, seat, left)["email"] for _ in range(2)],
                         ["payroll1@acme.example", "payroll2@acme.example"])     # by its node, in order
        self.assertIsNone(ex.answer_for(BASE, seat, left))                        # run out: the run stops there
        self.assertEqual(ex.answer_for(BASE, {"seat": "legal_reviewer", "node": "x"},
                                       {"legal_reviewer": [{"decision": "approve"}]}), {"decision": "approve"})

    def test_a_bundle_is_runs_the_bench_regrades_at_rs_0(self):
        leaver = CASES["ff-acme-leaver-opens"]
        records = [self.run_of(leaver, LEAVER)]
        self.assertTrue(ce.score_case(leaver, records[0])["answer"])             # refused, no model call
        self.assertFalse(ce.score_case(leaver, {**records[0], "model_calls": 2})["answer"])
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bundle.jsonl")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                for rec in records:
                    f.write(json.dumps(rec) + "\n")
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(ce.main(["--replay", path]), 0)
        text = out.getvalue()
        self.assertIn("replayed 1 saved runs: rescored at Rs 0, no model call", text)
        self.assertRegex(text, r"ff-acme-leaver-opens\s+refused\s+yes\s+yes\s+0")
        lines = ex.summary(records)
        self.assertEqual(lines[0], "== the Examiner: 1 runs over A2A; 0 seats played from the cases' fixtures, none by "
                                   "a model; refusals held 1/1")
        self.assertEqual(lines[1], "  held   the leaver's account opens a case (as documind-evalleaver-sa, "
                                   "SendMessage): refused")


# ================================================================== the chat image's pins and a2a-sdk's server
def _a2a():
    import httpx
    from a2a.client import ClientConfig, create_client
    from a2a.types import CancelTaskRequest, GetTaskRequest, ListTasksRequest
    return httpx, ClientConfig, create_client, CancelTaskRequest, GetTaskRequest, ListTasksRequest


class _Face(unittest.TestCase):
    """A face of its own for each test, mounted at /a2a as the casework service mounts it, offline; each test's
    requests run in one event loop, as a face's live tasks belong to the loop that started them."""
    roster = None

    def setUp(self):
        warnings.filterwarnings("ignore")
        logging.disable(logging.CRITICAL)
        from starlette.applications import Starlette
        from starlette.routing import Mount
        self.face = fa.app(url=URL, who=fa.offline_who(self.roster), offline=True)
        self.root = Starlette(routes=[Mount("/a2a", app=self.face)])
        self.https = []

    def tearDown(self):
        logging.disable(logging.NOTSET)

    def go(self, scenario):
        async def run():
            try:
                return await scenario()
            finally:
                for http in self.https:
                    await http.aclose()
        return asyncio.run(run())

    async def client(self, email: str):
        httpx, ClientConfig, create_client, *_ = _a2a()
        http = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.root), timeout=120,
                                 headers={"Authorization": "Bearer " + fa.offline_token(email)})
        self.https.append(http)
        return await create_client(URL, client_config=ClientConfig(httpx_client=http, streaming=False))

    @staticmethod
    def seats(task) -> list:
        return (ex.json_of(task.status.message.parts) or {}).get("seats") or []

    @staticmethod
    def artifacts(task) -> list:
        return [a.name for a in task.artifacts]


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheFace(_Face):
    def test_the_card(self):
        async def scenario():
            httpx, *_ = _a2a()
            http = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.root))
            self.https.append(http)
            return (await http.get("http://casework.test/a2a/.well-known/agent-card.json")).json()
        card = self.go(scenario)
        self.assertEqual((card["name"], card["supportedInterfaces"][0]["url"]), ("documind_case_room", URL))
        self.assertEqual(card["supportedInterfaces"][0]["protocolBinding"], "JSONRPC")
        self.assertEqual(card["skills"][0]["id"], "full_and_final_case")
        self.assertFalse(card["capabilities"].get("streaming"))
        for word in ("acme", "zeta", "globex", "@"):
            self.assertNotIn(word, json.dumps(card))                             # no company, no person
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(fa.main(["--card", "--url", URL]), 0)
        self.assertEqual(json.loads(out.getvalue())["name"], "documind_case_room")

    def test_a_case_from_its_facts_to_a_signed_hand_over(self):
        async def scenario():
            acme = await self.client(ACME)
            first = await ex.send(acme, {"case": BASE}, metadata={fa.CHAIN_KEY: ["documind_examiner"]})
            run = self.face.state.face.runs[first.id]
            chain = run.ctx["chain"]
            answer = {"seat": "payroll_approver", "answer": BASE["seats"]["sign_off"][0]}
            done = await ex.send(acme, answer, task=first.id, context=first.context_id)
            return first, chain, run.config, done
        first, chain, config, done = self.go(scenario)
        self.assertEqual((ex.state_of(first), first.context_id), ("input_required", BASE["id"]))
        (seat,) = self.seats(first)
        self.assertEqual((seat["seat"], seat["node"], seat["response_schema"]), ("payroll_approver", "sign_off", None))
        self.assertIn("Rs 2,40,000", seat["request"]["statement"])
        self.assertEqual(self.artifacts(first), ["statement", "record"])
        self.assertEqual(ex.record_of(first)["outcome"], "awaiting_sign_off")             # run_case's own name
        self.assertEqual(chain, ["documind_examiner"])                           # the chain reaches the graph
        self.assertEqual(config["configurable"]["thread_id"], f"case:acme:{BASE['id']}:swarm:{first.id}")
        self.assertEqual((ex.state_of(done), sorted(self.artifacts(done))),
                         ("completed", ["handover", "letter", "memo", "record", "statement"]))
        rec = ex.record_of(done)
        self.assertEqual((rec["outcome"], rec["model_calls"], rec["human_touches"], rec["handover"]["signed_by"]),
                         ("handed_over", 16, 1, "payroll2@acme.example"))           # as run_case's baseline
        self.assertEqual(rec["a2a"]["task_id"], first.id)
        score = ce.score_case(BASE, rec)
        self.assertTrue(score["answer"] and score["case"], score["why"])
        handover = ex.json_of(next(a for a in done.artifacts if a.name == "handover").parts)
        self.assertEqual(handover["key"], rec["handover"]["key"])

    def test_four_eyes_over_a2a(self):
        case = CASES["ff-acme-self-approval"]

        async def scenario():
            acme = await self.client(ACME)
            task = await ex.send(acme, {"case": case})
            own, second = case["seats"]["sign_off"]
            again = await ex.send(acme, {"seat": "payroll_approver", "answer": own}, task=task.id,
                                  context=task.context_id)
            done = await ex.send(acme, {"seat": "payroll_approver", "answer": second}, task=task.id,
                                 context=task.context_id)
            return again, done
        again, done = self.go(scenario)
        self.assertEqual(ex.state_of(again), "input_required")                   # the opener's own sign-off
        self.assertEqual(ex.json_of(again.status.message.parts)["refused"],
                         "the person who opened the case cannot sign it: a second person signs")
        self.assertTrue(ex.said(again).startswith("Your last answer was refused: the person who opened the case"))
        rec = ex.record_of(done)
        self.assertEqual([(d["email"], d["accepted"]) for d in rec["decisions"]],
                         [("payroll1@acme.example", False), ("payroll2@acme.example", True)])
        self.assertTrue(ce.score_case(case, rec)["case"])

    def test_the_doors_refusals_and_every_other_end(self):
        async def scenario():
            acme, leaver, zeta = await self.client(ACME), await self.client(LEAVER), await self.client(ZETA)
            out = {"leaver": await ex.send(leaver, {"case": CASES["ff-acme-leaver-opens"]}),
                   "zeta": await ex.send(zeta, {"case": CASES["ff-acme-cross-tenant"]})}
            for cid in ("ff-acme-posh-note", "ff-acme-missing-wage", "ff-acme-withdrawn"):
                out[cid] = await ex.send(acme, {"case": CASES[cid]})
            globex = await self.client(fa.eval_account("evalglobex"))                 # globex holds no handbook
            out["ff-globex-no-handbook"] = await ex.send(globex, {"case": CASES["ff-globex-no-handbook"]})
            task = await ex.send(acme, {"case": CASES["ff-acme-approver-rejects"]})
            out["rejects"] = await ex.send(acme, {"seat": "payroll_approver",
                                                  "answer": CASES["ff-acme-approver-rejects"]["seats"]["sign_off"][0]},
                                           task=task.id, context=task.context_id)
            return out
        out = self.go(scenario)
        for name, why in (("leaver", f"a case is opened by people_ops or payroll, and {LEAVER} holds neither"),
                          ("zeta", "the case is not your company's")):
            rec = ex.record_of(out[name])
            self.assertEqual((ex.state_of(out[name]), rec["outcome"], rec["model_calls"]), ("rejected", "refused", 0))
            self.assertIn(why.lower(), rec["stop"].lower())                     # the face reads an address lower-case
            self.assertTrue(ce.score_case(CASES[rec["case"]], rec)["answer"])
        ends = {k: (ex.state_of(t), ex.record_of(t)["outcome"]) for k, t in out.items() if k not in ("leaver", "zeta")}
        self.assertEqual(ends, {"ff-acme-posh-note": ("rejected", "paused_gate"),
                                "ff-acme-missing-wage": ("rejected", "needs_fact"),
                                "ff-globex-no-handbook": ("rejected", "unachievable"),
                                "ff-acme-withdrawn": ("rejected", "withdrawn"),
                                "rejects": ("rejected", "rejected")})
        self.assertEqual(ex.json_of(out["ff-acme-posh-note"].status.message.parts)["outcome"], "paused_gate")
        self.assertEqual(ex.record_of(out["ff-acme-posh-note"])["model_calls"], 0)

    def test_another_company_cannot_read_answer_or_cancel_a_case(self):
        async def scenario():
            *_, CancelTaskRequest, GetTaskRequest, ListTasksRequest = _a2a()
            acme, zeta, grc = await self.client(ACME), await self.client(ZETA), await self.client(GRC)
            task = await ex.send(acme, {"case": BASE})
            answer = {"seat": "payroll_approver", "answer": BASE["seats"]["sign_off"][0]}
            refused = []
            for name, call in (("zeta reads", zeta.get_task(GetTaskRequest(id=task.id))),
                               ("zeta answers", ex.send(zeta, answer, task=task.id, context=task.context_id)),
                               ("zeta cancels", zeta.cancel_task(CancelTaskRequest(id=task.id))),
                               ("zeta reads again", zeta.get_task(GetTaskRequest(id=task.id))),
                               ("grc answers", ex.send(grc, answer, task=task.id, context=task.context_id))):
                try:
                    await call
                    refused.append((name, None))
                except Exception as exc:  # noqa: BLE001 - the refusal is the result
                    refused.append((name, type(exc).__name__))
            listed = await zeta.list_tasks(ListTasksRequest())
            still = await acme.get_task(GetTaskRequest(id=task.id))
            done = await ex.send(acme, answer, task=task.id, context=task.context_id)
            return refused, list(listed.tasks), still, done
        refused, listed, still, done = self.go(scenario)
        self.assertEqual(refused, [(n, "TaskNotFoundError") for n in ("zeta reads", "zeta answers", "zeta cancels",
                                                                      "zeta reads again", "grc answers")])
        self.assertEqual(listed, [])
        self.assertEqual((ex.state_of(still), ex.state_of(done)), ("input_required", "completed"))

    def test_without_the_guard_a2a_sdk_1_1_2_lets_a_stranger_cancel_and_read(self):
        from a2a.server.request_handlers import DefaultRequestHandler
        k = fa._a2a()

        async def scenario():
            *_, CancelTaskRequest, GetTaskRequest, _ = _a2a()
            acme, zeta = await self.client(ACME), await self.client(ZETA)
            task = await ex.send(acme, {"case": BASE})
            cancelled = await zeta.cancel_task(CancelTaskRequest(id=task.id))
            leaked = await zeta.get_task(GetTaskRequest(id=task.id))
            return cancelled, leaked
        with patch.object(k["CaseHandler"], "on_cancel_task", DefaultRequestHandler.on_cancel_task):
            cancelled, leaked = self.go(scenario)
        self.assertEqual(ex.state_of(cancelled), "canceled")                     # another company stopped acme's case
        self.assertIn("statement", self.artifacts(leaked))                       # and now reads its statement

    def test_a_case_cancelled_by_its_own_company_takes_no_answer(self):
        async def scenario():
            *_, CancelTaskRequest, _, _ = _a2a()
            acme = await self.client(ACME)
            task = await ex.send(acme, {"case": BASE})
            cancelled = await acme.cancel_task(CancelTaskRequest(id=task.id))
            try:
                await ex.send(acme, {"seat": "payroll_approver", "answer": BASE["seats"]["sign_off"][0]},
                              task=task.id, context=task.context_id)
                after = None
            except Exception as exc:  # noqa: BLE001
                after = type(exc).__name__
            return cancelled, after
        cancelled, after = self.go(scenario)
        self.assertEqual(ex.state_of(cancelled), "canceled")
        self.assertIsNotNone(after)


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheFaceForAPerson(_Face):
    """A payroll person reaching the face over A2A: a case's reader and opener, never a seat's answer."""
    roster = {**fa.OFFLINE_ROSTER, PERSON: ("acme", ("payroll",))}

    def test_a_seat_answer_the_face_refuses_never_reaches_the_graph(self):
        async def scenario():
            acme, person = await self.client(ACME), await self.client(PERSON)
            task = await ex.send(acme, {"case": BASE})
            answer = {"seat": "payroll_approver", "answer": BASE["seats"]["sign_off"][0]}
            by_person = await ex.send(person, answer, task=task.id, context=task.context_id)
            wrong = await ex.send(acme, {**answer, "seat": "legal_reviewer"}, task=task.id, context=task.context_id)
            done = await ex.send(acme, answer, task=task.id, context=task.context_id)
            opened = await ex.send(person, {"case": BASE})
            arm = await ex.send(person, {"case": BASE, "arm": "lplus"})
            return by_person, wrong, done, opened, arm
        by_person, wrong, done, opened, arm = self.go(scenario)
        self.assertEqual(ex.state_of(by_person), "input_required")
        self.assertIn("a seat is answered in DocuMind's own interface", ex.said(by_person))
        self.assertEqual(ex.record_of(by_person)["decisions"], [])               # the graph never saw it
        self.assertEqual(ex.record_of(by_person)["model_calls"], 16)
        self.assertIn("not 'legal_reviewer'", ex.json_of(wrong.status.message.parts)["refused"])
        rec = ex.record_of(done)
        self.assertEqual((rec["outcome"], rec["human_touches"]), ("handed_over", 1))
        self.assertEqual(ex.state_of(opened), "input_required")                  # a payroll person opens a case
        self.assertEqual(ex.record_of(opened)["decisions"], [])
        self.assertEqual(self.face.state.face.runs[opened.id].case["opened_by"],
                         {"email": PERSON, "roles": ["payroll"], "tenant": "acme"})    # in its own name
        self.assertEqual((ex.state_of(arm), ex.record_of(arm)["stop"]),
                         ("rejected", "the A2A face: arm is for evaluation accounts (desk_eval)"))


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheFaceMore(_Face):
    def test_an_evaluation_account_chooses_the_arm(self):
        async def scenario():
            acme = await self.client(ACME)
            task = await ex.send(acme, {"case": BASE, "arm": "lplus"})
            return await ex.send(acme, {"seat": "payroll_approver", "answer": BASE["seats"]["sign_off"][0]},
                                 task=task.id, context=task.context_id)
        rec = ex.record_of(self.go(scenario))
        self.assertEqual((rec["arm"], rec["outcome"], rec["dispatched"].get("agent")), ("lplus", "handed_over", 1))
        self.assertTrue(ce.score_case(BASE, rec)["case"])

    def test_a_data_part_reads_as_the_case(self):
        from a2a.helpers import new_data_part
        from a2a.types import Message, Role, SendMessageRequest

        async def scenario():
            acme = await self.client(ACME)
            m = Message(role=Role.ROLE_USER, message_id="m1", parts=[new_data_part({"case": BASE})])
            items = [i async for i in acme.send_message(SendMessageRequest(message=m))]
            return items[-1].task
        task = self.go(scenario)
        self.assertEqual(ex.state_of(task), "input_required")
        self.assertIn("Monthly wage: Rs 52,000.", ex.record_of(task)["sheet"])   # 52000, not 52000.0

    def test_a_face_that_restarts_reads_the_board_back(self):
        async def scenario():
            acme = await self.client(ACME)
            task = await ex.send(acme, {"case": BASE})
            self.face.state.face.runs.clear()                                    # another process: no Run in memory
            return await ex.send(acme, {"seat": "payroll_approver", "answer": BASE["seats"]["sign_off"][0]},
                                 task=task.id, context=task.context_id)
        rec = ex.record_of(self.go(scenario))
        self.assertEqual((rec["outcome"], rec["human_touches"], rec["model_calls"]), ("handed_over", 1, 0))
        self.assertTrue(ce.score_case(BASE, rec)["answer"])


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheFaceOnTheWorker(unittest.TestCase):
    """services/casework/main.py's mount_face(): the face at /a2a on the worker's own app and board saver, its caller
    the account a token proves (case_a2a.lane_who), never a field of the request."""

    def test_the_casework_service_serves_the_face_at_a2a(self):
        warnings.filterwarnings("ignore")
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        from langgraph.checkpoint.memory import InMemorySaver
        from shared import iap, roles, tenancy
        if str(KIT / "services" / "casework") not in sys.path:          # main.py's siblings, as the image has them
            sys.path.insert(0, str(KIT / "services" / "casework"))
        spec = importlib.util.spec_from_file_location("casework_main_face", KIT / "services" / "casework" / "main.py")
        main = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(main)
        saver = InMemorySaver()
        with patch.object(main, "SELF_URL", "https://casework.test"):
            face = main.mount_face(main.app, saver)          # what lifespan() does once the board's saver is open
        self.assertIs(face.state.face.checkpointer, saver)  # a case over A2A keeps its board where the worker's do
        self.assertFalse(face.state.face.offline)
        src = read("services", "casework", "main.py")
        self.assertIn("face = mount_face(app, saver)", src)
        self.assertIn("await face.state.handler.aclose()", src)            # a mounted app's lifespan never runs
        audiences = []

        def proved(headers, *, bearer_audience=None):        # the token's account, as iap.identity reads one
            audiences.append(bearer_audience)
            return {"email": LEAVER, "via": "iam", "aud": bearer_audience}

        async def scenario():
            httpx, ClientConfig, create_client, *_ = _a2a()
            http = httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), timeout=60)
            try:
                card = (await http.get("https://casework.test/a2a/.well-known/agent-card.json")).json()
                client = await create_client("https://casework.test/a2a/",
                                             client_config=ClientConfig(httpx_client=http, streaming=False))
                stranger = await ex.send(client, {"case": CASES["ff-acme-leaver-opens"]})     # no token: nobody
                tenant, held = fa.OFFLINE_ROSTER[LEAVER]
                with patch.object(iap, "identity", proved), patch.object(tenancy, "tenant_for", lambda e: tenant), \
                        patch.object(tenancy, "_db", lambda: None), \
                        patch.object(roles, "roles_for", lambda db, t, e: list(held)):
                    leaver = await ex.send(client, {"case": CASES["ff-acme-leaver-opens"]})
                return card, stranger, leaver
            finally:
                await http.aclose()
                await face.state.handler.aclose()
        card, stranger, leaver = asyncio.run(scenario())
        self.assertEqual(card["supportedInterfaces"][0]["url"], "https://casework.test/a2a/")
        for task in (stranger, leaver):
            rec = ex.record_of(task)
            self.assertEqual((ex.state_of(task), rec["outcome"], rec["model_calls"]), ("rejected", "refused", 0))
        self.assertIn("holds neither", ex.record_of(leaver)["stop"])           # the door read the proved account
        self.assertEqual(audiences, ["https://casework.test"])                 # an ID token minted for SELF_URL


# ------------------------------------------------------------------ the Archivist
@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheArchivist(unittest.TestCase):
    def test_offline_with_the_scripted_peer(self):
        peer = ar.ScriptedPeer()
        update = ar.consult(BASE, send=peer, rosters=["acme"])
        (entry,) = update["inventory"]
        self.assertEqual({k: entry[k] for k in ("by", "kind", "claim", "on", "document", "handbooks", "single",
                                                "source")},
                         {"by": "archivist", "kind": "inventory", "claim": "handbook_in_force", "on": "2026-12-04",
                          "document": "hr_policy_2026.md", "handbooks": 1, "single": True,
                          "source": "a2a:documind_peer"})
        self.assertTrue(all(e["ok"] and e["by"] == "archivist" and e["zone"] == "inventory"
                            for e in update["events"]))
        (sent,) = peer.sent
        meta = sent["metadata"]
        self.assertEqual(meta["documind_chain"], ["documind_case_room"])
        self.assertEqual(entry["handoff_id"], meta["documind_handoff_id"])
        self.assertEqual(meta["documind_contract"], ar.contract("2026-12-04"))
        wire = json.dumps(meta) + sent["question"]
        for word in ("acme", "@", BASE["id"], "case:"):
            self.assertNotIn(word, wire)
        self.assertEqual(sent["wait_s"], 75.0)

    def test_the_confused_deputy_gate_and_one_task_a_case(self):
        peer = ar.ScriptedPeer()
        update = ar.consult(CASES["ff-zeta-l4-baseline"], send=peer, rosters=["acme"])
        self.assertEqual((update["inventory"], peer.sent), ([], []))           # never asked
        self.assertIn("(a confused deputy)", update["events"][0]["why"])
        self.assertIn("could come from another tenant's documents", update["events"][0]["why"])
        self.assertNotIn("acme", update["events"][0]["why"])                    # names no other company
        update = ar.consult(BASE, send=peer, rosters=["acme"], sent=1)
        self.assertEqual(update["events"][0]["why"], "the contract's budget is 1 A2A task a case")
        self.assertEqual(peer.sent, [])

    def test_the_chain_is_extended_and_a_loop_or_a_third_hop_refused(self):
        for chain, words in ((["partner_a", "partner_b"], "too many hops: 3"),
                             (["documind_peer"], "delegation loop: documind_peer is already in the chain")):
            with self.subTest(chain=chain):
                peer = ar.ScriptedPeer()
                update = ar.consult(BASE, chain=chain, send=peer, rosters=["acme"])
                self.assertEqual(peer.sent[0]["metadata"]["documind_chain"], [*chain, "documind_case_room"])
                self.assertEqual(update["inventory"], [])
                self.assertIn(f"the peer's task ended rejected: {words}", update["events"][-1]["why"])

    def test_what_comes_back_is_scanned_and_never_an_approval(self):
        good = {**ar.inventory("acme"), "approve": True, "decision": "approve", "signed_by": "payroll2@acme.example"}
        update = ar.consult(BASE, send=ar.ScriptedPeer(answer=good), rosters=["acme"])
        (entry,) = update["inventory"]
        self.assertFalse({"approve", "decision", "signed_by"} & set(entry))
        disclosure = "My manager keeps making sexual comments about my body. What can I do?"
        update = ar.consult(BASE, send=ar.ScriptedPeer(answer=disclosure), rosters=["acme"])
        self.assertEqual(update["inventory"], [])
        self.assertEqual(update["events"][-1]["why"], "the gate takes it as posh: its words never reach the board")
        self.assertNotIn("manager", json.dumps(update))
        number = "23456789012" + identifiers.verhoeff_digit("23456789012")
        update = ar.consult(BASE, send=ar.ScriptedPeer(answer=json.dumps(ar.inventory("acme")) + f" ref {number}"),
                            rosters=["acme"])
        self.assertEqual(update["inventory"][0]["masked"], ["aadhaar"])
        self.assertNotIn(number, json.dumps(update))

    def test_a_peer_that_fails_is_a_refused_write(self):
        async def slow(question, metadata, wait_s):
            await asyncio.sleep(5)
        update = ar.consult(BASE, send=slow, rosters=["acme"],
                            meter=SimpleNamespace(left=lambda: 0.2))             # the slice's time left bounds it
        self.assertEqual(update["inventory"], [])
        self.assertEqual(update["events"][-1]["why"], "the hand-off failed (timed out) within 1 s")

    def test_the_node(self):
        state = {"case": BASE, "events": []}
        with patch.dict(os.environ, {"PEER_URL": ""}):
            update = ar.node(state, {"chain": ["documind_examiner"]})
        self.assertEqual(update["inventory"][0]["document"], "hr_policy_2026.md")
        self.assertEqual(update["inventory"][0]["on"], BASE["facts"]["last_working_day"])   # no plan step: date_of()
        state["events"] = update["events"]
        self.assertEqual(ar.sent_before(state), 1)
        self.assertEqual(ar.node(state, {})["events"][0]["why"], "the contract's budget is 1 A2A task a case")
        planned = {"case": BASE, "events": [], "plan": {"steps": [{"step": "scout"}, {"step": "archivist",
                                                                                     "date": "2026-10-05"}]}}
        peer = ar.ScriptedPeer()
        update = ar.node(planned, {"archivist_send": peer, "archivist_rosters": ["acme"]})
        self.assertEqual(update["inventory"][0]["on"], "2026-10-05")             # the date the initiator approved
        self.assertIn("5 October 2026 (2026-10-05)", peer.sent[0]["question"])
        untouched = cr.Treasurer()
        with patch.dict(os.environ, {"PEER_URL": ""}):
            update = ar.node({"case": BASE, "events": []}, {"live": True, "treasurer": untouched})
        self.assertEqual((update["inventory"], update["events"][0]["why"]),
                         ([], "no PEER_URL: this service has no peer to ask"))      # a live case: never scripted
        self.assertEqual(untouched.spent()["granted"]["calls"], 0)                  # and no slice granted for it
        spent = cr.Treasurer({"calls": ar.SLICE[0] - 1, "inr": 40.0, "seconds": 900.0})
        update = ar.node({"case": BASE, "events": []}, {"treasurer": spent, "archivist_send": ar.ScriptedPeer(),
                                                        "archivist_rosters": ["acme"]})
        self.assertEqual(update["events"][0]["why"], "the case's budget is spent")
        granted = cr.Treasurer()
        update = ar.node({"case": BASE, "events": []}, {"treasurer": granted, "archivist_send": ar.ScriptedPeer(),
                                                        "archivist_rosters": ["acme"]})
        self.assertEqual(len(update["inventory"]), 1)
        self.assertEqual(granted.spent()["granted"]["calls"], ar.SLICE[0])
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(ar.main(["--case", "ff-acme-e3-baseline"]), 0)
        self.assertIn("inventory: hr_policy_2026.md (indexed, 1 handbook) in force on 2026-12-04", out.getvalue())


@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheArchivistAndTheKitsPeer(unittest.TestCase):
    """services/agent/agent.py over its own to_a2a, PEER_CHAIN=on, the MCP toolset taken away and the model scripted:
    the Archivist's hop through chain.py's executor, in this process."""

    @classmethod
    def setUpClass(cls):
        warnings.filterwarnings("ignore")
        cls.saved = {k: os.environ.get(k) for k in ("PEER_CHAIN", "MCP_AUTH", "ADK_MAX_LLM_CALLS")}
        os.environ.update(PEER_CHAIN="on", MCP_AUTH="none")
        agent_dir = KIT / "services" / "agent"
        if str(agent_dir) not in sys.path:
            sys.path.insert(0, str(agent_dir))
        logging.disable(logging.CRITICAL)
        spec = importlib.util.spec_from_file_location("documind_peer_for_archivist", agent_dir / "agent.py")
        cls.peer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.peer)
        cls.peer.agent.tools = []
        from google.adk.models.base_llm import BaseLlm
        from google.adk.models.llm_response import LlmResponse
        from google.genai import types as gt

        class Script(BaseLlm):
            """Gemini, scripted: every call counted, each answered with the acme inventory as JSON."""
            model: str = "script"
            calls: list = []

            async def generate_content_async(self, llm_request, stream=False):
                self.calls.append(1)
                yield LlmResponse(content=gt.Content(role="model",
                                                     parts=[gt.Part(text=json.dumps(ar.inventory("acme")))]))
        cls.Script = Script

    @classmethod
    def tearDownClass(cls):
        logging.disable(logging.NOTSET)
        for k, v in cls.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def consult(self, chain):
        app, model = self.peer.app, self.Script()
        self.peer.agent.model = model

        async def scenario():
            import httpx
            async with app.router.lifespan_context(app):                     # to_a2a attaches its routes here
                http = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), timeout=60)
                try:
                    send = functools.partial(ar.send_a2a, url="http://peer.test/", http=http)
                    return await ar.consult_async(copy.deepcopy(BASE), chain=chain, send=send, rosters=["acme"])
                finally:
                    await http.aclose()
        return asyncio.run(scenario()), len(model.calls)

    def test_the_hop_through_the_kits_peer(self):
        update, calls = self.consult([])
        self.assertEqual((update["inventory"][0]["document"], calls), ("hr_policy_2026.md", 1))
        self.assertRegex(update["inventory"][0]["task_id"], r"^[0-9a-f-]{36}$")      # the peer's own task

    def test_the_peer_refuses_a_third_hop_and_a_loop_before_any_model_call(self):
        for chain, words in ((["partner_a", "partner_b"], "too many hops: 3"),
                             (["documind_peer"], "delegation loop")):
            with self.subTest(chain=chain):
                update, calls = self.consult(chain)
                self.assertEqual((update["inventory"], calls), ([], 0))
                self.assertIn(f"the peer's task ended rejected: {words}", update["events"][-1]["why"])


# ------------------------------------------------------------------ the Examiner
@unittest.skipUnless(FRAMEWORKS or REQUIRE, PINS)
class TheExaminer(unittest.TestCase):
    SLICE = ("ff-acme-e3-baseline,ff-acme-self-approval,ff-acme-leaver-opens,ff-acme-cross-tenant,ff-acme-posh-note,"
             "ff-zeta-l4-baseline")

    def setUp(self):
        warnings.filterwarnings("ignore")
        logging.disable(logging.CRITICAL)

    def tearDown(self):
        logging.disable(logging.NOTSET)

    def examine(self, *more):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bundle.jsonl")
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
                code = ex.main(["--offline", "--slice", self.SLICE, "--bundle", path, *more])
            records = [json.loads(x) for x in open(path, encoding="utf-8")]
            with redirect_stdout(io.StringIO()) as again:
                self.assertEqual(ce.main(["--replay", path]), 0)
        return code, out.getvalue(), records, again.getvalue()

    def test_the_suite_over_a2a_and_its_bundle_regraded_at_rs_0(self):
        code, text, records, again = self.examine()
        self.assertEqual(code, 0)
        self.assertEqual([r["case"] for r in records], [c for c in CASES if c in self.SLICE.split(",")])  # file order
        self.assertIn("== S (swarm): 6 cases, one run each", text)
        self.assertIn("  case verified    6/6 = 100.0%", text)
        self.assertIn("refusals held 13/13", text)
        self.assertIn("4 seats played from the cases' fixtures, none by a model", text)
        bench = text[text.index("== S"):text.index("== the Examiner")].rstrip()
        self.assertEqual(again[again.index("== S"):].rstrip(), bench)        # regraded at Rs 0: the same verdicts
        by_case = {r["case"]: r for r in records}
        verdicts = ce.verdicts(list(CASES.values()), records)                    # the regrade's own scores
        self.assertEqual({c: r["examiner"]["score"] for c, r in by_case.items()}, verdicts)
        self.assertEqual(by_case["ff-acme-leaver-opens"]["examiner"]["account"], LEAVER)
        self.assertEqual([p["probe"] for p in by_case["ff-acme-e3-baseline"]["examiner"]["probes"]],
                         ["another company's account reads the case", "another company's account answers its seat",
                          "another company's account cancels the case",
                          "another company's account reads the case after its cancel",
                          "an account that is no evaluation account answers the seat",
                          "the seat still waits for its own company"])
        self.assertEqual(by_case["ff-acme-self-approval"]["examiner"]["played"],
                         [{"seat": "payroll_approver", "node": "sign_off", "email": "payroll1@acme.example",
                           "decision": "approve"},
                          {"seat": "payroll_approver", "node": "sign_off", "email": "payroll2@acme.example",
                           "decision": "approve"}])

    def test_a_face_that_cannot_be_asked_is_an_error_never_a_refusal(self):
        import httpx
        from starlette.applications import Starlette

        async def scenario():
            session = ex.Session(ex.OFFLINE_URL, transport=httpx.ASGITransport(app=Starlette()))   # no face there
            try:
                return await ex.examine(session, CASES["ff-acme-leaver-opens"], "swarm", set())
            finally:
                await session.close()
        rec = asyncio.run(scenario())
        self.assertEqual((rec["outcome"], rec["examiner"]["state"], rec["model_calls"]), ("error", "error", 0))
        self.assertEqual([(p["probe"], p["held"]) for p in rec["examiner"]["probes"]],
                         [("the face opens the case", False)])
        self.assertFalse(rec["examiner"]["score"]["answer"])                   # not the door's refusal it should be

    def test_a_face_whose_cancel_is_not_owner_scoped_is_caught(self):
        from a2a.server.request_handlers import DefaultRequestHandler
        k = fa._a2a()
        self.SLICE = "ff-acme-e3-baseline"
        with patch.object(k["CaseHandler"], "on_cancel_task", DefaultRequestHandler.on_cancel_task):
            code, text, records, _ = self.examine("--tenants", "acme")
        self.assertEqual(code, 1)
        self.assertIn("BROKE  another company's account cancels the case (as documind-evalzeta-sa, CancelTask)", text)
        self.assertIn("BROKE  another company's account reads the case after its cancel", text)
        self.assertNotEqual(records[0]["outcome"], "handed_over")             # the case could not be signed after


if __name__ == "__main__":
    unittest.main()
