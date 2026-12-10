#!/usr/bin/env python3
"""The Case Room's board, kept (the Case Room report's Phases 2 and 3): the LangGraph state commands/case_room.py
builds, checkpointed by the chat service's own saver on Cloud SQL under a thread id hashed from the tenant and the case,
so a case outlives the process that started it. Another process, a later delivery of the casework worker, or a payroll
person's sign-off two days later resumes it where it stopped, with Command(resume=...), as the four-eyes approval
resumes a paused turn (services/chat/approval.py, verified across processes on 8 October 2026).

    case_key(tenant, case_id[, arm])    the sha256 of the tenant and the case (and the arm), as hex: the lease's key
    thread_id(tenant, case_id[, arm])   the board's thread: "case:" and case_key(). The bench names the arm, as it runs
                                        three arms of one case side by side; the casework worker runs one, and does not
    config(tenant, case_id[, arm])      the graph's config as case_room.run_case() writes it: the thread and 200 steps
    checkpointer(url=None, stack=None)  the saver. A Cloud SQL Postgres URL is the chat service's PostgresSaver, on its
                                        connection pool and settings (services/chat/agent.py); a file path is a
                                        SqliteSaver (the laptop's lane, lesson 8.5); none is an InMemorySaver
    casework_mode(tenant, settings)     the tenant's casework switch: off, shadow or on (tenant_settings.casework)
    budget_left(granted)                what a case may still be granted, after its earlier deliveries
    Board(saver, ...)                   the graph built once on the saver, as the casework worker drives it
                                        (services/casework/worker.py): a case's state, a delivery's context, and a run
                                        that drains at a step's end when it is asked to

THE THREAD. The tenant is inside the hash, so two companies' cases with one id never share a board, and the thread is
built here from the tenant and the case a caller was checked against, never taken from a request. The hash keeps the
tenant's and the case's names out of the checkpoint tables, which the case board shares with the chat service's
conversations (tenant:user:session, agent.thread_config(): three parts and no "case:" prefix, so the two never meet)
and which lessons 6.6 and 6.8 read back row by row. It is not a secret: whoever knows the tenant and the case can
compute it.

THE TABLES are the chat service's own, in its Cloud SQL database: migrate.py creates them once, as a job, and no
service calls setup() (lesson 8.5's rule: its migrations lock). The worker mounts the same DSN secret.

DURABILITY. LangGraph 1.2.12 refuses durability="sync" on this graph: the parent hands the setting to every subgraph,
and the tool loop of each role that searches or calculates (case_room.tool_loop()) is a create_agent compiled with
checkpointer=False, whose loop then waits on a checkpoint future it never made (pregel/main.py:
loop._put_checkpoint_fut, an AttributeError; found on 26 October 2026). The board runs with the default, "async":
each step's checkpoint is written while the next step runs, and every one is written before a run returns, drained
or not. So the worker writes the hand-over only after its run has returned, and keys it, so a step run again writes
nothing twice.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
from contextlib import nullcontext
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
for _p in (str(KIT / "commands"), str(KIT / "services" / "chat"), str(KIT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

PREFIX = "case:"
RECURSION = 200                       # case_room.run_case()'s recursion_limit
POSTGRES = ("postgresql://", "postgres://")
SWITCH = "casework"                   # the field of tenant_settings/{tenant}
MODES = ("off", "shadow", "on")


# ----------------------------------------------------------------------------- the thread
def case_key(tenant: str, case_id: str, arm: str | None = None) -> str:
    """The sha256 of the tenant and the case (and the arm, when one is named), as 64 hex digits. Both are required:
    a case is always a tenant's."""
    if not isinstance(tenant, str) or not tenant or not isinstance(case_id, str) or not case_id:
        raise ValueError("a case's board needs its tenant and its case id")
    parts = [tenant, case_id] + ([arm] if arm else [])
    return hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode("utf-8")).hexdigest()


def thread_id(tenant: str, case_id: str, arm: str | None = None) -> str:
    """The board's thread: "case:" and case_key()."""
    return PREFIX + case_key(tenant, case_id, arm)


def config(tenant: str, case_id: str, arm: str | None = None) -> dict:
    """The graph's config, as case_room.run_case() writes it, on the board's thread."""
    return {"configurable": {"thread_id": thread_id(tenant, case_id, arm)}, "recursion_limit": RECURSION}


# ----------------------------------------------------------------------------- the saver
def checkpointer(url: str | None = None, stack=None):
    """The board's saver. A postgresql:// URL (the chat service's CHECKPOINT_DSN, from Secret Manager) is a
    PostgresSaver on a connection pool opened as agent.build_checkpointer() opens it: autocommit, prepare_threshold=0
    and dict_row, which the saver requires of psycopg 3; Cloud Run reaches Cloud SQL through the socket the DSN's host=
    names. A file path is a SqliteSaver on that file; "memory", or nothing, is an InMemorySaver, which dies with the
    process. Any other URL is refused. With an ExitStack the pool or the file is closed when it closes; without one it
    is kept for the life of the process, as a service keeps it. setup() is not called on Postgres: migrate.py's job
    created the tables (the SqliteSaver makes its own on first use)."""
    if not url or url == "memory":
        from langgraph.checkpoint.memory import InMemorySaver
        return InMemorySaver()
    if url.startswith(POSTGRES):
        from langgraph.checkpoint.postgres import PostgresSaver
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool
        pool = ConnectionPool(url, min_size=1, max_size=4, open=True,
                              kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row})
        if stack is not None:
            stack.callback(pool.close)
        return PostgresSaver(pool)
    if "://" in url:
        raise ValueError(f"{url.split('://', 1)[0]}:// is not a board: a Cloud SQL Postgres URL or a file path")
    from langgraph.checkpoint.sqlite import SqliteSaver
    Path(url).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(url, check_same_thread=False)
    if stack is not None:
        stack.callback(conn.close)
    return SqliteSaver(conn)


# ----------------------------------------------------------------------------- the switch
def casework_mode(tenant: str, settings, unread: str | None = "off") -> str | None:
    """The tenant's casework switch, tenant_settings/{tenant}.casework, as the Desk reads desk_route (services/chat/
    desk.py, desk_mode()): off, shadow or on. off refuses a new case and drains an open one at its next step; shadow
    runs a case and hands nothing over; on runs it. settings is the tenant_settings document, or a callable that reads
    it for a tenant (the worker's, read at most once a minute). Anything else - no document, no field, a typo, None -
    is off: the Case Room runs for a company only once its administrator says so. A read that raises is `unread`: off
    unless the caller says what it read last (the worker keeps a delivery's first reading), or None for a caller that
    must tell an unread switch apart (the worker answers 503, and Pub/Sub delivers again)."""
    try:
        doc = settings(tenant) if callable(settings) else settings
    except Exception:  # noqa: BLE001 - an unread switch is the caller's to decide
        return unread
    mode = str(doc.get(SWITCH) or "off").strip().lower() if isinstance(doc, dict) else "off"
    return mode if mode in MODES else "off"


# ----------------------------------------------------------------------------- the budget, across deliveries
def budget_left(granted: dict | None = None) -> dict:
    """What a case may still be granted: case_room.BUDGET less the slices its earlier deliveries were granted. The
    treasurer's conservation rule holds across deliveries too: however many runs carry a case, its slices never sum
    past its budget."""
    import case_room
    granted = granted or {}
    return {k: max(0.0, float(case_room.BUDGET[k]) - float(granted.get(k) or 0)) for k in case_room.BUDGET}


# ----------------------------------------------------------------------------- the board, as the worker drives it
class Board:
    """The Case Room's graph for one arm, compiled once on a saver, and the three things the casework worker asks of it.

        state(tenant, case_id)       {"values": the board, "next": the nodes still to run, "waiting": what each pause
                                     asks}: values is {} for a case never run, next and waiting empty for one ended
        context(case, granted)       a delivery's runtime context, as run_case() makes it: the model every role calls
                                     (scripted(case) offline, one gemini() for the process live), a Treasurer at the
                                     budget the case has left, and the list of model calls; extra keys go in beside
        run(case, context, how=...)  start ("start", with the case), go on from where it stopped ("continue"), answer
                                     a pause ("resume", with the value), or go on with the facts a board waiting on
                                     one was supplied ("supply", with shared/ff_case.facts_supplied()'s facts: written
                                     as the gatekeeper's, case_room.supplied_update()). on_step(values, nodes) is called
                                     at each step's end with the board and the nodes that ran; a reason it returns
                                     drains the run before the next step. ("ran", None) or ("drained", the reason)

    corpus puts the kit's corpus in rag-api's place for each run (case_room.offline_corpus()); it follows live unless
    given, so a test that holds the corpus already passes False."""

    def __init__(self, saver, arm: str = "swarm", live: bool = False, corpus: bool | None = None, llm=None):
        import case_room
        self.arm, self.live, self._llm = arm, live, llm
        self.corpus = (not live) if corpus is None else corpus
        self.graph = case_room.build(arm, saver)

    def config(self, tenant: str, case_id: str) -> dict:
        return config(tenant, case_id)

    def state(self, tenant: str, case_id: str) -> dict:
        snap = self.graph.get_state(self.config(tenant, case_id))
        return {"values": dict(snap.values or {}), "next": list(snap.next or ()),
                "waiting": [i.value for i in snap.interrupts or ()]}

    def context(self, case: dict, granted: dict | None = None, **extra) -> dict:
        import case_room
        if self._llm is None and self.live:
            self._llm = case_room.gemini()
        llm = self._llm if self._llm is not None else case_room.scripted(case)
        return {"llm": llm, "treasurer": case_room.Treasurer(budget_left(granted)), "calls": [], "live": self.live,
                **extra}

    def run(self, case: dict, context: dict, how: str = "start", value=None, on_step=None) -> tuple[str, str | None]:
        import case_room
        from langgraph.errors import GraphDrained
        from langgraph.runtime import RunControl
        from langgraph.types import Command
        if how not in ("start", "continue", "resume", "supply"):
            raise ValueError("a run starts, continues, resumes, or goes on with facts supplied")
        config = self.config(case["tenant"], case["id"])
        if how == "supply":                  # the board waits on a fact: the facts written as the gatekeeper's
            values = self.state(case["tenant"], case["id"])["values"]
            self.graph.update_state(config, case_room.supplied_update(values, value), as_node="open_case")
        inp = {"case": case, "arm": self.arm} if how == "start" else Command(resume=value) if how == "resume" else None
        control, nodes = RunControl(), []
        with case_room.offline_corpus() if self.corpus else nullcontext():
            try:
                for mode, data in self.graph.stream(inp, config, context=context,
                                                    control=control, stream_mode=["updates", "values"]):
                    if mode == "updates":
                        nodes += [n for n in data if n != "__interrupt__"]
                    elif nodes and on_step is not None:       # the first values are the board before any step
                        why = on_step(data, list(nodes))
                        nodes = []
                        if why:
                            control.request_drain(why)
            except GraphDrained as drained:
                return "drained", drained.reason
        return "ran", None
