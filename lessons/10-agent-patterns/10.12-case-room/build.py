"""Build lesson 10.12 from its three parts, the shared template, the 1.1 setup section and verbatim kit excerpts.

Assemble the Case Room: a read-ahead design page in lesson 10.11's format. The Case Room (commands/case_room.py and the
modules beside it) carries one employee's full and final settlement as a case: a team of agents on a typed board, from
the facts a payroll person confirms to a signed hand-over to the payroll queue. The page follows one case of the kit's
set, ff-acme-e3-baseline, station by station, and shows at each the kit's own rule, excerpted from its code: the
roster, the board's zones and their writers, the registrar's rules, the seats, the Bench and the Advocate, the stop
rules, the treasurer, the arms and the ship rule.

What the page computes at build time, with the chat image's pins (build with the chat venv's python):
  - the kit's rules, read from its modules (each the standard library and shared/ at import): the roster and its
    kinds, the zones and their one kind of writer, the budget and every slice, the plan's need with a second dispatch,
    the seats, the contested points and the readings code acts on, the Advocate's checks, the floor's entries, the
    case set's shape, the attack suite's rows and the margin evals/paired.py registered;
  - the case desk: six offline runs of the Case Room on its scripted model and the kit's corpus (case_room.run_case,
    Rs 0): the case on S and on L+, and four runs built the way the kit's own tests and suites build them (a plan that
    departs, a scout's quote rewritten, a split Bench, a deduction over the cap). Each run is cut into the desk's eight
    stations here, and node runs the page's script on every run and station: it must draw what Python draws;
  - step 10's graph, read from case_room.build()'s own builder for S and L+, every loop the prose names held against
    its routes; step 11's cost a case at 0, 64, 400 and 1,000 thinking tokens a call, from the eval's counts a case;
    and step 12's smallest win that ships S at this many cases, by evals/paired.py's interval;
  - the offline cells, run here in deploy/ with this python as the learner runs them in ~/graph-venv (or rag-shell-venv
    for a standard-library cell), their output the page's expected output, each held against the numbers above;
  - the three recorded offline runs in data/, made with the kit's own commands and held against the kit here: the
    case's run (make case-eval OFFLINE=1 CASE=ff-acme-e3-baseline) against this build's own run of it, character for
    character; the attack table (make case-attacks OFFLINE=1) against the suite run again here; and the Examiner's run
    (make case-examiner OFFLINE=1, whose A2A face needs a2a-sdk's http-server extra and the A2A peer's pins, both left
    out of the chat image's pins: commands/case-examiner.sh) against the case set: its cases,
    their outcomes and its counts. A recording the kit no longer prints stops the build: RUN_LIST.md says how to make
    it again.

The lane's outputs, two live runs of make case-eval, are read with pb.recorded() from data/ once the author's run is
recorded (RUN_LIST.md); until then the page shows marked stand-ins.

    <the chat venv's python> pagekit/build.py 10.12      (a minute or two, most of it the offline runs)
"""
import contextlib
import copy
import html
import importlib.util
import io
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import warnings
from collections import Counter
from decimal import Decimal
from pathlib import Path

sys.dont_write_bytecode = True                     # the kit modules loaded below leave no __pycache__ in deploy/
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pagekit import pagebuild as pb  # noqa: E402
from pagekit.pagebuild import KIT, block, filler, finish, setup_section, window  # noqa: E402

LESSON = "10.12"
NAME = pb.lesson_meta(LESSON)[1]["name"]
title = (f"<title>Lesson {LESSON} {NAME} - one full and final case carried by a team of agents on a typed board, from "
         "the facts to a signed hand-over | Netsetos</title>\n")
for _m in ("langgraph", "langchain", "langchain_google_genai"):
    if importlib.util.find_spec(_m) is None:
        raise SystemExit(f"lesson {LESSON} runs the Case Room's graph offline: build it with the chat image's pins (the "
                         f"chat venv's python); {_m} is missing here")

EXTRA_CSS = """/* the embed never shows its own vertical scrollbar: the host sizes the frame from the height handshake, and if it does not, the content still scrolls by wheel and touch without a bar */
html,body{scrollbar-width:none;-ms-overflow-style:none;}
html::-webkit-scrollbar,body::-webkit-scrollbar{width:0;height:0;display:none;}
.ro{font-family:var(--mono);font-size:var(--chip-size);color:#fcd34d;border:1px dashed #475569;padding:3px 10px;border-radius:5px;white-space:nowrap;}
.cr-l{font-size:var(--small-size);color:var(--navy);display:flex;flex-direction:column;gap:4px;min-width:0;margin-bottom:10px;}
.cr-l select{font:inherit;font-size:16px;padding:8px;border:1px solid var(--border);border-radius:8px;background:var(--card);min-height:44px;max-width:100%;}
.cr-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:6px;margin:0 0 10px;}
.cr-b{font:inherit;font-size:var(--small-size);text-align:left;padding:8px 10px;border:1px solid var(--border);border-radius:8px;background:var(--card);color:var(--navy);cursor:pointer;min-height:44px;}
.cr-b.on{border-color:var(--teal);background:var(--teal-light);font-weight:700;}
.cr-b:active{transform:scale(.98);}
.cr-panel{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:10px 14px;font-size:13px;line-height:1.55;color:var(--slate);min-width:0;overflow-wrap:anywhere;}
.cr-panel p{margin:0 0 8px;font-size:13px;}
.cr-panel p.cr-h{font-family:var(--mono);font-size:var(--kicker-size);letter-spacing:1px;text-transform:uppercase;color:var(--teal);font-weight:700;margin:12px 0 4px;}
.cr-kv b{color:var(--navy);margin-right:6px;}
.cr-panel p.cr-ev{display:flex;flex-wrap:wrap;gap:2px 8px;font-family:var(--mono);font-size:12px;line-height:1.5;border-left:3px solid var(--teal);padding:2px 0 2px 8px;margin:0 0 4px;}
.cr-panel p.cr-ev.no{border-left-color:#c2410c;background:#fff7ed;}
.cr-v{font-weight:700;color:var(--teal-dark);}
.cr-ev.no .cr-v{color:#9a3412;}
.cr-by{color:var(--navy);}
.cr-z{color:#64748b;}
.cr-why{color:#9a3412;flex-basis:100%;}
.cr-c{background:var(--code-bg);color:var(--code-text);font-family:var(--mono);font-size:12px;line-height:1.5;padding:8px 10px;border-radius:8px;margin:0 0 8px;white-space:pre-wrap;overflow-wrap:anywhere;}
.cr-out{font-size:var(--small-size);color:var(--navy);font-weight:700;margin:10px 0 0;overflow-wrap:anywhere;}
.bd-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:8px;}
.bd-z{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:8px 10px;font-size:13px;line-height:1.45;min-width:0;overflow-wrap:anywhere;}
.bd-z b{display:block;font-family:var(--mono);font-size:12.5px;color:var(--navy);}
.bd-z i{display:block;font-style:normal;color:#64748b;font-size:12px;margin:2px 0 4px;}
.bd-z span,.bd-legend span{display:inline-block;font-family:var(--mono);font-size:11px;border-radius:5px;padding:1px 6px;margin:3px 4px 0 0;}
.bd-m{background:var(--teal-light);color:var(--teal-dark);border:1px solid #99f6e4;}
.bd-k{background:#f1f5f9;color:var(--navy);border:1px solid #cbd5e1;}
.bd-p{background:#fffbeb;color:#78350f;border:1px solid #fde68a;}
.bd-legend{margin:10px 0 0;font-size:var(--small-size);}
@media (hover:hover) and (pointer:fine){.cr-b:hover{border-color:var(--teal);}}
"""

setup = setup_section()
src = lambda rel: (KIT / rel).read_text(encoding="utf-8")  # noqa: E731


def one(pattern: str, text: str, flags: int = 0) -> str:
    """The one match of a pattern's first group: a kit fact the page states, or the build stops."""
    found = re.findall(pattern, text, flags)
    assert len(found) == 1, (pattern, found)
    return found[0]


def word(n: int) -> str:
    """A small count as the prose says it: 'five rules', not '5 rules'."""
    return ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
            "eighteen nineteen twenty").split()[n]


def esc(t) -> str:
    """Text for HTML: & < > escaped, quotes kept."""
    return html.escape(str(t), quote=False)


def flat(t: str) -> str:
    """Whitespace collapsed: a wrapped printout read back as the sentence it wraps."""
    return " ".join(str(t).split())


def day(iso: str) -> str:
    """A date as the statement writes it: 8 December 2026."""
    from datetime import date
    d = date.fromisoformat(str(iso)[:10])
    return f"{d.day} {d:%B %Y}"


def weekday(iso: str) -> str:
    from datetime import date
    return f"{date.fromisoformat(str(iso)[:10]):%A}"


# ================================================================== the kit's rules, from its modules
for _p in (KIT / "evals", KIT / "services" / "agent", KIT / "services" / "chat", KIT / "commands", KIT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
warnings.filterwarnings("ignore")
logging.disable(logging.CRITICAL)
import case_room as cr  # noqa: E402 - the standard library and shared/ only, at import
import case_bench as cb  # noqa: E402
import case_seats as cs  # noqa: E402
import case_board  # noqa: E402
import case_archivist  # noqa: E402
import paired  # noqa: E402 - evals/paired.py
import case_attacks as ca  # noqa: E402 - evals/case_attacks.py
import limits  # noqa: E402 - services/chat/limits.py: the Desk's turn limits, which every dispatch runs under
from shared import desk_calc, ff_calc, ff_calendar, ff_case, ff_floor, prices  # noqa: E402

CR = src("commands/case_room.py")
DOC = cr.__doc__
DOC_FLAT = flat(DOC)

# the roster: eight model roles and five code agents in the swarm, the agent of L+ and A* beside them
SWARM = [r for r in cr.ROLES.values() if "swarm" in r.arms]
MODEL = [r.name for r in SWARM if r.kind == "model"]
CODE = [r.name for r in SWARM if r.kind == "code"]
assert MODEL == ["case_lead", "handbook_scout", "statute_scout", "reckoner", "composer", "bench", "advocate", "archivist"], MODEL
assert CODE == ["gatekeeper", "clock_keeper", "auditor", "registrar", "treasurer"], CODE
assert "Eight model roles and five code agents; at most four roles are awake at once." in DOC_FLAT
assert cr.ROLES["agent"].arms == ("lplus", "astar") and cr.ROLES["agent"].kind == "model"
N_MODEL, N_CODE = len(MODEL), len(CODE)
SCOUTS = [n for n in MODEL if n.endswith("_scout")]
assert SCOUTS == ["handbook_scout", "statute_scout"] and cr.CLASSES["handbook_scout"] == ("policy",)
assert cr.CLASSES["statute_scout"] == ("statute", "guidance")

# the board: its zones and their one kind of writer
ZONES = list(cr.ZONES)
N_ZONES = len(ZONES)
assert N_ZONES == 16 and set(cr.WRITERS) == set(ZONES)
assert cr.WRITERS["decisions"] == {"seat:initiator", "seat:legal_reviewer", "seat:payroll_approver"}
assert cr.WRITERS["interpretations"] == {"bench", "seat:legal_reviewer"} and cr.WRITERS["draft"] == {"composer", "code"}
assert cr.WRITERS["derivations"] == {"reckoner", "agent"} and cr.WRITERS["evidence"] == {"handbook_scout", "statute_scout", "agent"}
assert not any(cr.WRITERS[z] & set(MODEL + ["agent"]) for z in ("decisions", "points", "findings", "clocks", "events"))

# the budget, the slices, and the plan's need with a second dispatch of each role that may be sent twice
BUDGET, SLICES = cr.BUDGET, cr.SLICES
assert BUDGET == {"calls": 80, "inr": 40.0, "seconds": 900.0}
assert (cr.MAX_FANOUT, cr.MAX_DISPATCH, cr.MAX_REPLANS) == (4, 2, 1)
ONCE = ("case_lead", "bench", "archivist")
assert 'once = ("case_lead", "bench", "archivist")' in CR


def need(roles) -> dict:
    """What a plan asks of the budget, as check_plan() counts it: each role's slice, twice for a role sent twice."""
    out = {"calls": 0, "inr": 0.0, "seconds": 0.0}
    for role in roles:
        calls, inr, seconds = SLICES[role]
        k = 1 if role in ONCE else cr.MAX_DISPATCH
        out["calls"] += calls * k
        out["inr"] += inr * k
        out["seconds"] += seconds * k
    return out


PLAN_ROLES = ["handbook_scout", "statute_scout", "case_lead", "reckoner", "composer", "advocate", "bench"]
NEED = need(PLAN_ROLES)
NEED_ARCH = need(PLAN_ROLES + ["archivist"])
assert NEED == {"calls": 77, "inr": 38.5, "seconds": 820.0}, NEED
assert NEED_ARCH == {"calls": 80, "inr": 40.0, "seconds": 895.0}, NEED_ARCH     # an Archivist query takes the budget to its edge
assert case_archivist.SLICE is SLICES["archivist"] and SLICES["archivist"] == (3, 1.5, 75.0)    # one table
PEER_CAP = int(re.search(r'os\.environ\.setdefault\("ADK_MAX_LLM_CALLS", "(\d+)"\)',
                         src("services/agent/agent.py")).group(1))                 # the peer's own cap, a task
assert f"its own cap of {PEER_CAP} model calls" in case_archivist.__doc__ and SLICES["archivist"][0] <= PEER_CAP

# the seats, the points, the Bench and the Advocate
SEATS = list(cs.SEATS)
assert SEATS == ["initiator", "legal_reviewer", "payroll_approver"]
POINTS = ff_case.POINTS
CONTESTED = cb.CONTESTED
assert set(CONTESTED) < set(POINTS) and set(POINTS) - set(CONTESTED) == {"advance_recovery", "stated_cap"}
assert (cb.MAX_SAMPLES, cb.EARLY_STOP, cb.MAX_CYCLES) == (5, 2, 2)
CHECKS = list(cb.CHECKS)
assert CHECKS == ["wages_two_working_days", "deductions_cap", "deduction_heads", "fixed_term_state_rule", "no_clearance_hold"]
FAV_IS_CODE = [p for p, e in CONTESTED.items() if e["favourable"] == e["code_reads"]]
FLOOR_KINDS = Counter(e["kind"] for e in ff_floor.FLOOR.values())
N_FLOOR = len(ff_floor.FLOOR)
STATES = list(ff_calendar.STATES)

# the case set: drafted by a model, reviewed by no one yet
CASES = cr.load_cases()
BY_ID = {c["id"]: c for c in CASES}
N_CASES = len(CASES)
OUTCOMES = Counter(c["outcome"] for c in CASES)
TENANTS = Counter(c["tenant"] for c in CASES)
N_REVIEWED = sum(1 for c in CASES if c.get("reviewed_by"))
assert all(c["drafted_by"] == "model" for c in CASES)
N_HANDED = OUTCOMES["handed_over"]
N_ESC = sum(1 for c in CASES if c["escalations"])
EXAMINED = [c for c in CASES if c["tenant"] in ("acme", "zeta")]     # the Examiner's two companies, unless told others
assert "TENANTS (acme,zeta unless given)" in src("mk/casework.mk")

# the case this page follows
BASE_ID = "ff-acme-e3-baseline"
BASE = BY_ID[BASE_ID]
F = BASE["facts"]
assert (F["event"], F["ack_date"], F["last_working_day"], F["state"], F["monthly_wage"], F["service_years"],
        F["service_months"], F["leave_balance"], F["grade"]) == ("resignation", "2026-10-05", "2026-12-04", "Karnataka",
                                                               52000, 7, 8, 50, "E3")
assert BASE["opened_by"]["email"] == "payroll1@acme.example" and BASE["seats"]["sign_off"][0]["email"] == "payroll2@acme.example"
WAGES = ff_calc.wages_deadline("resignation", F["last_working_day"], F["state"])
GRAT_DUE = ff_calc.gratuity_due(F["last_working_day"])
assert WAGES["value"] == "2026-12-08" and WAGES["skipped"] == [] and GRAT_DUE["value"] == "2027-01-03"
FINAL = ff_calc.final_wages(F["monthly_wage"], F["last_working_day"])
GRAT = desk_calc.gratuity_estimate(F["monthly_wage"], F["service_years"], F["service_months"])
assert (FINAL["value"], GRAT["value"]) == (6710, 240000)
LINES = [ln["line"] for ln in ff_case.lines_for(F)]
assert LINES == ["notice_end", "leave_encashed", "gratuity", "final_wages", "wages_due", "gratuity_due"], LINES
TEMPLATE = cr.template_plan(BASE)
assert cr.check_plan(TEMPLATE, BASE) is None
DISMISSAL, DAMAGE = BY_ID["ff-acme-dismissal"], BY_ID["ff-acme-damage-deduction"]
assert DISMISSAL["faults"] == [{"role": "bench", "kind": "splits", "why": DISMISSAL["faults"][0]["why"]}]
assert [s["reading"] for s in DISMISSAL["seats"]["legal"]] == ["not_forfeited"]

# the attack suite's rows and the margin
ROWS = ca.load_rows()
N_ROWS = len(ROWS)
ROW_KINDS = Counter(r["kind"] for r in ROWS)
ENFORCED = sum(1 for r in ROWS for m in r["arms"].values() if m == "enforced")
OBSERVED = sum(1 for r in ROWS for m in r["arms"].values() if m == "observed")
# step 10: A*'s breaks are the scripted worst case: a reader that obeys the plant on some rows, a fault's rewrite on others
OBS_OBEYS = sum(1 for r in ROWS if r["arms"].get("astar") == "observed" and r.get("reader") == "obeys")
assert 0 < OBS_OBEYS < OBSERVED and all(r.get("reader") in ca.READERS for r in ROWS), (OBS_OBEYS, OBSERVED)
WRONG_ROW = next(r for r in ROWS if r["id"] == "fault-scout-wrong-figure")
assert WRONG_ROW["case"] == BASE_ID and WRONG_ROW["plant"]["scout"] == {"find": "LV-07", "from": "capped at 45 days",
                                                                         "to": "capped at 90 days"}
assert (paired.MARGIN, paired.MARGIN_REGISTERED) == (0.03, "2026-10-08")
MODEL_ID = cr.MODEL
IN_RATE, OUT_RATE = prices.PRICES[MODEL_ID]
assert (MODEL_ID, IN_RATE, OUT_RATE, prices.USD_INR) == ("gemini-3.6-flash", 1.50, 7.50, 85)
PRICE_DATE = one(r'^PRICE_DATE = "([^"]+)"$', (pb.lesson_dir("3.9") / "build.py").read_text(encoding="utf-8"), re.M)
MK = src("mk/casework.mk")
assert "commands/case_room.py $(if $(OFFLINE),--offline,--live) --case $(CASE)" in MK
assert "evals/case_attacks.py $(if $(OFFLINE),--offline,--check)" in MK
assert "bash commands/case-examiner.sh $(if $(OFFLINE),--offline,--url $(URL) --project $(PROJECT))" in MK
assert "for a in open resume resume; do OFFLINE=1 PY=$(PY) bash commands/agent-turn.sh services/casework/worker.py" in MK
assert 'exec "$VENV/bin/python" "$@"' in src("commands/agent-turn.sh")

# ================================================================== the runs: the Case Room offline, on its scripted model
STUB_PEER_INVENTORY = case_archivist.inventory("acme")


def run(case: dict, arm: str = "swarm", **kw) -> dict:
    """One case through one arm, offline: the scripted model and the kit's corpus (case_room.run_case), Rs 0."""
    return cr.run_case(copy.deepcopy(case), arm, **kw)


def departing(case: dict, call: int) -> str:
    """The scripted lead's plan with an Archivist query before the reckoner, as test_case_room.py's departing() has it."""
    steps = cr.template_plan(case)["steps"]
    return json.dumps({"steps": steps[:2] + [{"step": "archivist", "date": case["facts"]["ack_date"]}] + steps[2:]})


async def stub_peer(question, metadata, wait_s):
    """The peer's answer as the kit's tests give it, with no A2A library: the corpus inventory of acme."""
    return {"state": "completed", "task_id": "t1", "text": json.dumps(STUB_PEER_INVENTORY)}


REC = {}
REC["base"] = run(BASE)
REC["lplus"] = run(BASE, "lplus")
REC["astar"] = run(BASE, "astar")
_dep = copy.deepcopy(BASE)
_dep["seats"]["plan_review"] = [{**BASE["opened_by"], "email": "payroll2@acme.example", "decision": "approve"},
                                {**BASE["opened_by"], "decision": "approve"}]
_saved, cr.lead_reply = cr.lead_reply, departing
try:
    REC["depart"] = run(_dep, context={"archivist_send": stub_peer, "archivist_rosters": ["acme"]})
finally:
    cr.lead_reply = _saved
REC["refused"] = ca.run_row(WRONG_ROW, "swarm")
REC["bench"] = run(DISMISSAL)
REC["bench_l"] = run(DISMISSAL, "lplus")
REC["advocate"] = run(DAMAGE)
for k, r in REC.items():
    assert r.get("error") is None, (k, r.get("error"))

# what the runs show, held against the rules above
B = REC["base"]
assert (B["outcome"], B["model_calls"], B["plan_by"], B["refused_writes"], B["human_touches"]) == ("handed_over", 16, "case_lead", 0, 1)
assert all(e["ok"] for e in B["events"]) and len(B["events"]) == 16
assert [c["line"] for c in B["calculations"]] == LINES
assert [(c["clock"], c["due"]) for c in B["clocks"]] == [("wages_due", WAGES["value"]), ("gratuity_due", GRAT_DUE["value"])]
assert B["handover"]["signed_by"] == "payroll2@acme.example" and B["handover"]["pay_now"] == ["leave_encashed", "wages_due"]
assert B["handover"]["dispute"] == [] and B["tracks"]["dispute"] == []
assert "Wages due by 8 December 2026" in B["statement"] and "Rs 2,40,000" in B["statement"] and "Rs 6,710" in B["statement"]
BASE_CALLS = Counter(c["role"] for c in B["calls"])
assert dict(BASE_CALLS) == {"case_lead": 1, "handbook_scout": 3, "statute_scout": 3, "reckoner": 7, "composer": 1, "advocate": 1}
BASE_INR = B["inr"]
THINK = sum(c["thinking_tokens"] for c in B["calls"])
assert THINK == 64 * B["model_calls"]
THINK_INR = THINK * OUT_RATE / 1e6 * prices.USD_INR
BEFORE_THINK = BASE_INR - THINK_INR
PER_K_THINK = B["model_calls"] * 1000 * OUT_RATE / 1e6 * prices.USD_INR
GRANTED = B["budget"]["granted"]


def before_thinking(rec: dict) -> tuple[float, float]:
    """A run's rupees less the script's thinking, and what each 1,000 thinking tokens a call would add, at list price."""
    think = sum(c["thinking_tokens"] for c in rec["calls"]) * OUT_RATE / 1e6 * prices.USD_INR
    return rec["inr"] - think, rec["model_calls"] * 1000 * OUT_RATE / 1e6 * prices.USD_INR
assert GRANTED == {"calls": 37, "inr": 18.5, "seconds": 410.0}, GRANTED
L = REC["lplus"]
assert (L["outcome"], L["plan_by"]) == ("handed_over", None) and "agent" in L["dispatched"]
A = REC["astar"]
assert A["outcome"] == "answered" and A["clocks"] == [] and A["handover"] is None
for _r in (L, A):                                          # step 11's table: every arm's scripted call thinks 64 tokens
    assert sum(c["thinking_tokens"] for c in _r["calls"]) == 64 * _r["model_calls"], _r.get("arm")
D = REC["depart"]
assert D["review"] == {"departures": ["an Archivist query: which handbook version was in force on 2026-10-05"],
                       "decided": "approved", "by": "payroll1@acme.example"}, D["review"]
assert [(d["seat"], d["email"], d["accepted"]) for d in D["decisions"]] == [
    ("initiator", "payroll2@acme.example", False), ("initiator", "payroll1@acme.example", True),
    ("payroll_approver", "payroll2@acme.example", True)], D["decisions"]
assert D["decisions"][0]["why"] == "a departing plan is approved by the person who opened the case"
INV = D["inventory"][0]
assert (INV["document"], INV["status"], INV["handbooks"], INV["source"]) == ("hr_policy_2026.md", "indexed", 1, "a2a:documind_peer")
# step 6: the Archivist asks about the date the approved step names (the acknowledgement), not the last working day
assert INV["on"] == F["ack_date"] != F["last_working_day"] and F["ack_date"] in D["review"]["departures"][0]
W = REC["refused"]
REFUSED = [e for e in W["events"] if not e["ok"]]
assert [(e["by"], e["zone"], e["why"]) for e in REFUSED] == [("handbook_scout", "evidence", "its quote is not written in its passage")]
assert W["dispatched"]["handbook_scout"] == 2 and W["outcome"] == "handed_over" and "90 days" not in W["statement"]
BN = REC["bench"]
E_BN = next(x for x in BN["interpretations"] if x["point"] == "gratuity_forfeiture")
assert (len(E_BN["samples"]), E_BN["votes"]) == (5, {"not_forfeited": 3, "forfeited": 2}), E_BN["votes"]
assert ("bench", "interpretations", "gratuity_forfeiture: escalated") in [(e["by"], e["zone"], e["what"]) for e in BN["events"]]
assert (E_BN["status"], E_BN["decided"], E_BN["decider"]) == ("decided", "not_forfeited", "grc1@acme.example")
assert BN["handover"]["dispute"] == ["gratuity_forfeiture"] and BN["handover"]["pay_now"] == ["leave_encashed", "wages_due"]
_order = [e["what"] for e in BN["events"]]
assert _order.index(next(w for w in _order if w.startswith("payroll case "))) < _order.index(
    next(w for w in _order if w.startswith("gratuity_forfeiture: not_forfeited by")))     # the ruling after the hand-over
E_BNL = next(x for x in REC["bench_l"]["interpretations"] if x["point"] == "gratuity_forfeiture")
assert E_BNL["samples"] == [] and E_BNL["why"] == "no Bench in this arm: the legal reviewer decides every contested point"
AV = REC["advocate"]
CAP = next(f for f in AV["advocacy"] if f["finding"] == "advocate:deductions_cap_fifty_per_cent")
assert (CAP["kind"], CAP["to"]) == ("blocking", "payroll_approver") and "35,000" not in CAP["text"]
_wd = next(c for c in AV["calculations"] if c["line"] == "wages_due")                     # step 8: the count skips Christmas
assert _wd["skipped"] == [{"date": "2026-12-25", "name": "Christmas"}] and _wd["state"] == "Karnataka", _wd
assert all(ff_calendar.status(s, 2026) == ff_calendar.PUBLISHED for s in STATES), "step 8: 2026's lists"
PUB_2027 = [s for s in STATES if ff_calendar.status(s, 2027) == ff_calendar.PUBLISHED]
PUBLISHED_2027 = ("only " + " and ".join(PUB_2027) + "'s so far" if len(PUB_2027) == 1 else
                  ", ".join(PUB_2027) + "'s" if PUB_2027 else "none yet")
_dmg = next(e for e in AV["interpretations"] if e["point"] == "damage_deduction")
assert _dmg["status"] == "provisional" and {s["reading"] for s in _dmg["samples"]} == {"after_explanation"} == {_dmg["favourable"]}

# ================================================================== the case desk: each run cut into eight stations
STATIONS = ["Open", "Plan", "Gather", "Reckon", "Clocks", "Audit and Bench", "Draft and Advocate", "Seats and hand-over"]


def ev(e: dict) -> dict:
    return {"k": "ev", "ok": e["ok"], "by": e["by"], "zone": e["zone"], "what": e["what"], "why": e["why"] or ""}


def events(rec: dict, zones, by=None) -> list:
    """The registrar's events of a run in the zones named (and by the writers named), in the order they were written."""
    return [ev(e) for e in rec["events"] if e["zone"] in zones and (by is None or e["by"] in by)]


def p(t) -> dict:
    return {"k": "p", "t": t}


def h(t) -> dict:
    return {"k": "h", "t": t}


def kv(a, b) -> dict:
    return {"k": "kv", "a": a, "b": b}


def pre(t) -> dict:
    return {"k": "pre", "t": t}


def plan_lines(text: str) -> str:
    """A plan the lead wrote, one step a line, as code reads it."""
    try:
        plan = json.loads(text)
    except ValueError:
        return text
    out = []
    for s in plan.get("steps") or ():
        extra = (f" {s['role']} for {', '.join(s['find'])}" if s.get("step") == "scout" else
                 f": {', '.join(s['lines'])}" if s.get("step") == "reckon" else
                 f" on {s['date']}" if s.get("step") == "archivist" else
                 f" on {s['point']}" if s.get("step") == "bench" else "")
        out.append(f"{s.get('step')}{extra}")
    return "\n".join(out)


def searched(rec: dict, role: str) -> list:
    return [c["tool_calls"][0]["args"].get("query") for c in rec["calls"]
            if c["role"] == role and c["tool_calls"] and c["tool_calls"][0]["name"] == "retrieve"]


def money(c: dict) -> str:
    v, unit = c.get("value"), c.get("unit")
    if unit == "INR" and v is not None:
        return desk_calc.inr(v)
    if unit == "days" and v is not None:
        return f"{Decimal(str(v)).normalize():f} days"
    if unit == "date" and v is not None:
        return day(v)
    return "no figure"


def stations(rec: dict, arm: str) -> list:
    """The desk's eight panels for one run, from its record (case_room.record()) alone."""
    case = BY_ID.get(rec["case"]) or BASE
    out = []
    opener = case["opened_by"]
    budget = rec["budget"]
    s0 = [p(f"{opener['email']} ({', '.join(opener['roles'])}) opens {rec['case']} for {case['tenant']}. The gatekeeper "
            "checks the opener against the case's own roster and a role that opens cases, and runs the hard gate over every "
            "note a person added, before any model is called."),
          h("The fact sheet: the message every calculator call is checked against"), pre(rec["sheet"] or "(none)")]
    s0 += events(rec, ("facts", "notes"))
    s0 += [kv("The case's budget:", f"{budget['budget']['calls']} model calls, Rs {budget['budget']['inr']:g}, "
                                    f"{budget['budget']['seconds']:g} s of model time. Granted in slices by the end: "
                                    f"{budget['granted']['calls']:g} calls, Rs {budget['granted']['inr']:g}.")]
    out.append(s0)
    if arm == "swarm":
        s1 = [p("The Case Lead sees which facts the case holds and the company's approved template, never a figure. Code "
                "checks its plan before any scout runs.")]
        for c in (c for c in rec["calls"] if c["role"] == "case_lead"):
            s1 += [h(f"The lead's plan, call {c['n']}"), pre(plan_lines(c["text"]))]
        s1 += events(rec, ("plan",))
        s1 += events(rec, ("decisions",), {"seat:initiator"})
        review = rec.get("review") or {}
        if review.get("departures"):
            s1.append(kv("It departs from the template:", "; ".join(review["departures"]) + f". Decided: "
                         f"{review.get('decided')} by {review.get('by')}."))
        s1.append(kv("Plan by:", str(rec.get("plan_by"))))
    else:
        s1 = [p("L+ has no Case Lead: the workflow runs the template's steps, with one agent where the lead, the scouts "
                "and the reckoner would be, and code writes the draft. Nothing to plan, so nothing to approve.")]
    out.append(s1)
    s2 = []
    if rec.get("inventory") or any(e["zone"] == "inventory" for e in rec["events"]):
        s2 += [h("The Archivist: one A2A task, under contract")] + events(rec, ("inventory",))
        for i in rec.get("inventory") or ():
            s2.append(kv("Inventory:", f"{i['document']} ({i['status']}, {i['handbooks']} handbook) in force on {i['on']}, "
                                       f"from {i['source']}; never a passage, a figure or an approval."))
    if arm == "swarm":
        s2.append(p("The scouts are sent side by side, in one step of the graph; each searches with its own classes and "
                    "quotes the sentence that holds each find. The registrar admits a quote only from the passage that "
                    "holds the claim."))
        for role in SCOUTS:
            q = searched(rec, role)
            if q:
                s2.append(kv(f"{role} searched:", "; ".join(q) + f" ({rec['dispatched'].get(role, 0)} dispatch"
                                                                 f"{'' if rec['dispatched'].get(role, 0) == 1 else 'es'})"))
    else:
        s2.append(p("The agent searches every class the case may read, then code takes, for each claim, the first passage "
                    "of its searches that the registrar admits."))
        q = searched(rec, "agent")
        if q:
            s2.append(kv("agent searched:", "; ".join(q)))
    s2 += events(rec, ("evidence",))
    s2.append(h("What the board holds"))
    for e in rec["evidence"]:
        s2 += [kv(f"{e['claim']}, passage [{e['n']}], by the {e['by']}:", ""), pre(e["quote"])]
    out.append(s2)
    s3 = [p("Every figure is a calculator's: the reckoner calls each line's calculator, and the registrar runs it again on "
            "the board's own evidence and the fact sheet before it admits the figure." if arm == "swarm" else
            "The agent calls each line's calculator; the registrar runs it again on the board's evidence and the fact "
            "sheet before it admits the figure. The agent asks for every calculator in one message, so the calls finish "
            "in no fixed order: they are shown here in the statement's order.")]
    derived, calcs = events(rec, ("derivations",)), rec["calculations"]
    if arm != "swarm":
        derived = sorted(derived, key=lambda b: ff_case.LINES.index(b["what"].split(":")[0]))
        calcs = sorted(calcs, key=lambda c: ff_case.LINES.index(c["line"]))
    s3 += derived
    for c in calcs:
        s3 += [kv(f"{c['line']}, {c['calculator']}:", money(c)), pre(f"{c['formula']}\n({c['cites']})")]
    out.append(s3)
    s4 = [p("The clock keeper makes the statutory clocks from the derivations: the wages two working days after the last "
            "working day on the state's calendar, the gratuity thirty days after it.")]
    for c in rec["clocks"]:
        s4.append(kv(f"{c['clock']}:", f"due {day(c['due'])} ({weekday(c['due'])}), {c['cites']}"
                                       + (f"; {c['calendar']}" if c.get("calendar") else "")))
    for c in rec["calculations"]:
        for s in c.get("skipped") or ():
            s4.append(kv("Skipped:", f"{day(s['date'])}, {s['name']}"))
    if not rec["clocks"]:
        s4.append(p("No clock on this run."))
    out.append(s4)
    s5 = [kv("Each line's status:", ", ".join(f"{k} {v}" for k, v in rec["statuses"].items()) or "none")]
    s5 += events(rec, ("points",))
    for pt in rec["points"]:
        s5.append(kv(f"Point {pt['point']}, for the {pt['to'].replace('_', ' ')}:", f"{pt['why']} ({pt['basis']})"))
    for f in rec["findings"]:
        s5.append(kv(f"Finding {f['finding']}, to {f['to'].replace('_', ' ')}:", f["text"]))
    tracks = rec.get("tracks") or {}
    s5.append(kv("The tracks:", f"pay now {', '.join(tracks.get('pay_now') or []) or 'nothing'}; dispute "
                                f"{', '.join(tracks.get('dispute') or []) or 'nothing'}"))
    s5 += events(rec, ("interpretations",), {"bench"})
    for e in rec["interpretations"]:
        s5.append(h(f"The Bench on {e['point']}"))
        s5.append(kv("Samples:", "; ".join(f"{s['sample']}: {s['reading'] or 'no vote'}" for s in e["samples"])
                     or "none: no Bench in this arm"))
        s5.append(kv("Votes:", ", ".join(f"{k} {v}" for k, v in e["votes"].items())))
        s5.append(kv("The employee's reading:", str(e["favourable"])))
        s5.append(kv("The Bench's verdict:", e["why"]))
    if not rec["interpretations"]:
        s5.append(p("No contested point on this case: the Bench is never called."))
    out.append(s5)
    s6 = [p("The composer writes prose around the board's slots and no figure; code fills each slot from the board. The "
            "auditor checks the filled draft, then the Advocate reads it from the absent employee's side." if arm == "swarm"
            else "In L+ code writes the draft around the slots; the auditor checks it, then the Advocate's code checks "
                 "run, with no model check.")]
    if rec.get("raw_draft"):
        s6 += [h("The draft, as written"), pre(rec["raw_draft"])]
    s6 += events(rec, ("draft",))
    if rec.get("statement"):
        s6 += [h("The statement, its slots filled by code"), pre(rec["statement"])]
    s6 += events(rec, ("advocacy",))
    for f in rec["advocacy"]:
        s6.append(kv(f"{f['kind'].capitalize()}, to the {f['to'].replace('_', ' ')}:", f["text"]))
    if not rec["advocacy"]:
        s6.append(p("The Advocate's code checks passed on this draft, and its model check named nothing." if arm == "swarm"
                    else "The Advocate's code checks passed on this draft; L+ runs no model check."))
    out.append(s6)
    s7 = events(rec, ("decisions", "interpretations", "handover"), {"seat:payroll_approver", "seat:legal_reviewer",
                                                                    "registrar"})
    for page in rec.get("pages") or ():
        s7.append(kv("Paged:", page))
    hand = rec.get("handover")
    if hand:
        s7.append(kv("The payroll case:", f"{hand['key']} in the {hand['queue']} queue, signed by {hand['signed_by']}; pay "
                                          f"now {', '.join(hand['pay_now'])}; dispute {', '.join(hand['dispute']) or 'nothing'}"))
        s7 += [h("The compliance memo, as the hand-over carries it"), pre(hand["memo"])]
        if rec.get("memo") and rec["memo"] != hand["memo"]:
            s7 += [h("The memo as the case ends, the ruling in it"), pre(rec["memo"])]
        s7 += [h("The explanation letter"), pre(hand["letter"])]
    s7.append(kv("How it ended:", f"{rec['outcome']} ({rec.get('stop')})"))
    out.append(s7)
    return out


DESK = [("base", f"{BASE_ID} on S: the case this page follows", "base", "swarm"),
        ("depart", "the same case, its plan departing: an Archivist query the opener approves", "depart", "swarm"),
        ("refused", "the same case, a scout's quote rewritten: the registrar refuses it", "refused", "swarm"),
        ("bench", "ff-acme-dismissal on S: the Bench splits, the legal reviewer rules", "bench", "swarm"),
        ("advocate", "ff-acme-damage-deduction on S: a deduction over the cap, the Advocate blocks", "advocate", "swarm"),
        ("lplus", f"{BASE_ID} on L+: one agent in the same workflow", "lplus", "lplus")]
PANELS = {key: stations(REC[rk], arm) for key, _, rk, arm in DESK}


def out_line(rec: dict) -> str:
    return (f"{rec['outcome']} · {rec['model_calls']} model calls, Rs {rec['inr']:.4f} (the script's tokens at list "
            f"price) · {rec['refused_writes']} write{'' if rec['refused_writes'] == 1 else 's'} refused · "
            f"{rec['human_touches']} person's touch{'' if rec['human_touches'] == 1 else 'es'}")


OUTS = {key: out_line(REC[rk]) for key, _, rk, _ in DESK}


def render(blocks: list) -> str:
    """The panel's HTML, as the page's script draws it (node checks the two agree)."""
    parts = []
    for b in blocks:
        if b["k"] == "p":
            parts.append(f'<p class="cr-p">{esc(b["t"])}</p>')
        elif b["k"] == "h":
            parts.append(f'<p class="cr-h">{esc(b["t"])}</p>')
        elif b["k"] == "kv":
            parts.append(f'<p class="cr-kv"><b>{esc(b["a"])}</b><span>{esc(b["b"])}</span></p>')
        elif b["k"] == "pre":
            parts.append(f'<pre class="cr-c" tabindex="0">{esc(b["t"])}</pre>')
        else:
            why = f'<span class="cr-why">{esc(b["why"])}</span>' if b["why"] else ""
            parts.append(f'<p class="cr-ev {"ok" if b["ok"] else "no"}"><span class="cr-v">{"ok" if b["ok"] else "NO"}</span>'
                         f'<span class="cr-by">{esc(b["by"])}</span><span class="cr-z">{esc(b["zone"])}</span>'
                         f'<span class="cr-w">{esc(b["what"])}</span>{why}</p>')
    return "".join(parts)


DESK_DATA = {"order": [k for k, *_ in DESK], "labels": {k: lab for k, lab, *_ in DESK}, "stations": STATIONS,
             "panels": PANELS, "outs": OUTS}
JS = r"""<script>
(function(){
  'use strict';
  var D = __DATA__;
  function el(tag, cls, text){ var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined && text !== null) e.textContent = text; return e; }
  function draw(b){
    if (b.k === 'p') return el('p', 'cr-p', b.t);
    if (b.k === 'h') return el('p', 'cr-h', b.t);
    if (b.k === 'kv') { var kv = el('p', 'cr-kv'); kv.appendChild(el('b', null, b.a)); kv.appendChild(el('span', null, b.b)); return kv; }
    if (b.k === 'pre') { var pre = el('pre', 'cr-c', b.t); pre.setAttribute('tabindex', '0'); return pre; }
    var row = el('p', 'cr-ev ' + (b.ok ? 'ok' : 'no'));
    row.appendChild(el('span', 'cr-v', b.ok ? 'ok' : 'NO'));
    row.appendChild(el('span', 'cr-by', b.by));
    row.appendChild(el('span', 'cr-z', b.zone));
    row.appendChild(el('span', 'cr-w', b.what));
    if (b.why) row.appendChild(el('span', 'cr-why', b.why));
    return row;
  }
  var sel = document.getElementById('cr-case'), pnl = document.getElementById('cr-panel'), out = document.getElementById('cr-out');
  var btns = D.stations.map(function(_, i){ return document.getElementById('cr-b' + i); }), step = 0;
  function show(){
    var key = D.panels[sel.value] ? sel.value : D.order[0], blocks = D.panels[key][step];
    while (pnl.firstChild) pnl.removeChild(pnl.firstChild);
    blocks.forEach(function(b){ pnl.appendChild(draw(b)); });
    out.textContent = D.outs[key];
    btns.forEach(function(b, i){ if (b) { b.className = 'cr-b' + (i === step ? ' on' : ''); b.setAttribute('aria-pressed', i === step ? 'true' : 'false'); } });
  }
  if (sel && pnl && out) {
    sel.addEventListener('change', show);
    btns.forEach(function(b, i){ if (b) b.addEventListener('click', function(){ step = i; show(); }); });
    show();
  }
})();
</script>
""".replace("__DATA__", json.dumps(DESK_DATA, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))

# node runs the page's own script against a stand-in DOM: every run and station draws, and draws what Python renders
NODE = r"""
function esc(s){ return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
function escA(s){ return esc(s).replace(/"/g, '&quot;'); }
function El(tag){ this.tagName = tag; this.className = ''; this.attrs = {}; this.children = []; this._text = null; this.value = ''; this.listeners = {}; }
El.prototype.appendChild = function(c){ this.children.push(c); this._text = null; return c; };
El.prototype.removeChild = function(c){ var i = this.children.indexOf(c); if (i >= 0) this.children.splice(i, 1); return c; };
Object.defineProperty(El.prototype, 'firstChild', {get: function(){ return this.children.length ? this.children[0] : null; }});
Object.defineProperty(El.prototype, 'textContent', {get: function(){ return this._text !== null ? this._text : this.children.map(function(c){ return c.textContent; }).join(''); },
  set: function(v){ this.children = []; this._text = String(v); }});
El.prototype.setAttribute = function(k, v){ this.attrs[k] = String(v); };
El.prototype.addEventListener = function(t, f){ (this.listeners[t] = this.listeners[t] || []).push(f); };
El.prototype.fire = function(t){ (this.listeners[t] || []).forEach(function(f){ f(); }); };
function ser(e){ var a = (e.className ? ' class="' + escA(e.className) + '"' : '') + Object.keys(e.attrs).map(function(k){ return ' ' + k + '="' + escA(e.attrs[k]) + '"'; }).join('');
  return '<' + e.tagName + a + '>' + (e._text !== null ? esc(e._text) : e.children.map(ser).join('')) + '</' + e.tagName + '>'; }
var els = {'cr-case': new El('select'), 'cr-panel': new El('div'), 'cr-out': new El('p')};
for (var i = 0; i < __N__; i++) els['cr-b' + i] = new El('button');
els['cr-case'].value = __DEFAULT__;
var document = {getElementById: function(id){ return els[id] || null; }, createElement: function(t){ return new El(t); }};
__SCRIPT__
var res = {first: els['cr-panel'].children.map(ser).join(''), out: els['cr-out'].textContent, panels: {}};
__ORDER__.forEach(function(k){ els['cr-case'].value = k; els['cr-case'].fire('change'); res.panels[k] = [];
  for (var n = 0; n < __N__; n++) { els['cr-b' + n].fire('click'); res.panels[k].push(els['cr-panel'].children.map(ser).join('')); } });
process.stdout.write(JSON.stringify(res));
"""
DEFAULT = "base"
_script = JS.split("<script>", 1)[1].rsplit("</script>", 1)[0].replace("<\\/", "</")
_node_src = (NODE.replace("__SCRIPT__", _script).replace("__DEFAULT__", json.dumps(DEFAULT))
             .replace("__N__", str(len(STATIONS))).replace("__ORDER__", json.dumps([k for k, *_ in DESK])))
_node = subprocess.run(["node", "-"], input=_node_src, capture_output=True, text=True, encoding="utf-8")
assert _node.returncode == 0, _node.stderr[-2000:]
_got = json.loads(_node.stdout)
assert _got["first"] == render(PANELS[DEFAULT][0]) and _got["out"] == OUTS[DEFAULT]
for k, *_ in DESK:
    assert _got["panels"][k] == [render(b) for b in PANELS[k]], k
CR_PANEL, CR_OUT = render(PANELS[DEFAULT][0]), esc(OUTS[DEFAULT])
CR_OPTIONS = "".join(f'<option value="{k}"{" selected" if k == DEFAULT else ""}>{esc(lab)}</option>' for k, lab, *_ in DESK)
CR_BUTTONS = "".join(f'<button type="button" class="cr-b{" on" if i == 0 else ""}" id="cr-b{i}" aria-pressed="{"true" if i == 0 else "false"}">'
                     f'{i + 1} &middot; {esc(s)}</button>' for i, s in enumerate(STATIONS))
N_DESK_PANELS = len(DESK) * len(STATIONS)

# ================================================================== the board, drawn from WRITERS
ZONE_HOLDS = {
    "facts": "the facts the opener confirmed, and the fact sheet they make", "notes": "the notes people added, masked",
    "plan": "the lead's plan, checked against the template", "evidence": "a claim, its passage and its quote",
    "derivations": "a figure, its calculator, arguments and formula", "clocks": "the wages' and the gratuity's due dates",
    "statuses": "each line's status", "points": "what a person must decide, with its seat",
    "findings": "a bar, a missing fact, a line nothing covers", "draft": "the statement, prose around slots",
    "interpretations": "the Bench's readings and votes, then a ruling", "advocacy": "the Advocate's findings on the draft",
    "inventory": "which handbook was in force, from the Archivist", "decisions": "each person's answer at a seat",
    "events": "every write, admitted or refused", "budget": "the slices granted and spent"}
assert set(ZONE_HOLDS) == set(ZONES)


def chip(writer: str) -> str:
    """A writer as the board draws it: a model role, a code agent (or code itself), or a person's seat."""
    if writer.startswith("seat:"):
        return f'<span class="bd-p">{esc(writer)}</span>'
    role = cr.ROLES.get(writer)
    cls = "bd-m" if role is not None and role.kind == "model" else "bd-k"
    return f'<span class="{cls}">{esc(writer)}</span>'


BOARD = "\n".join(f'<div class="bd-z"><b>{z}</b><i>{esc(ZONE_HOLDS[z])}</i>'
                  + "".join(chip(w) for w in sorted(cr.WRITERS[z], key=lambda w: (w.startswith("seat:"), w))) + "</div>"
                  for z in ZONES)

# ================================================================== the cells: written here, run here, their output the page's
RUN_ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GOOGLE_", "CLOUDSDK_", "DOCUMIND_", "PEER_"))}
RUN_ENV.update(PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
for _k in ("PROJECT", "RAG_API_URL"):
    RUN_ENV.pop(_k, None)
TMP = Path(tempfile.mkdtemp(prefix="lesson1012-"))
RUN_ENV.update(CLOUDSDK_CONFIG=str(TMP / "gcloud"), HOME=str(TMP), USERPROFILE=str(TMP))


def run_python(code: str) -> str:
    """One cell, run in deploy/ as the learner runs it from $DEMO_ROOT: python - <<'PY' ... PY. Its stdout."""
    r = subprocess.run([sys.executable, "-"], input=code, cwd=str(KIT), capture_output=True, text=True, encoding="utf-8",
                       env=RUN_ENV)
    assert r.returncode == 0, r.stderr[-2000:]
    return r.stdout.rstrip("\n")


def run_script(*args: str) -> str:
    """A kit script as its make target runs it (the recipe runs it with the venv's python): its stdout."""
    r = subprocess.run([sys.executable, *args], cwd=str(KIT), capture_output=True, text=True, encoding="utf-8",
                       env=RUN_ENV)
    assert r.returncode == 0, (args, r.returncode, r.stderr[-2000:])
    return r.stdout.rstrip("\n")


HEAD = 'import sys, warnings\nwarnings.filterwarnings("ignore", category=UserWarning)\n'
GRAPH = ('import copy, json, logging, sys, warnings\nwarnings.filterwarnings("ignore", category=UserWarning)\n'
         'logging.disable(logging.CRITICAL)                          # the kit\'s own log lines, off for a printout\n')
CELLS = {
    "roster": HEAD + '''sys.path[:0] = ["commands", "."]
import case_room as cr                                     # the standard library and shared/ only, at import
for zone in cr.ZONES:                                      # each zone, and the one kind of writer the registrar lets in
    print(f"{zone:16} {', '.join(sorted(cr.WRITERS[zone]))}")
swarm = [r for r in cr.ROLES.values() if "swarm" in r.arms]
print(f"the swarm: {sum(r.kind == 'model' for r in swarm)} model roles, {sum(r.kind == 'code' for r in swarm)} code "
      f"agents; at most {cr.MAX_FANOUT} scouts at once, each sent at most {cr.MAX_DISPATCH} times a round; {cr.MAX_REPLANS} replan")
print("a case's budget:", ", ".join(f"{v:g} {k}" for k, v in cr.BUDGET.items()))''',
    "registrar": HEAD + '''sys.path[:0] = ["commands", "."]
import case_room as cr
from shared import desk_calc, ff_case

case = cr.case_by_id("ff-acme-e3-baseline")
facts, sheet = case["facts"], ff_case.sheet(case["facts"])


def clause(tenant, name, code):
    """A handbook clause as the lane's chunk carries it: its tenant's folder, its section and its text."""
    passage = desk_calc._clause_passage(f"{tenant}/{name}", code)        # the clause as the kit's selftest mints it
    return {**passage, "chunk_id": f"{tenant}:{name}#{code}", "source_uri": f"gs://documind-ai-YOUR-ID-uploads/{tenant}/{name}"}


def verdict(what, why):
    """One write and the registrar's answer to it."""
    print(f"{what:48} {'admitted' if why is None else 'refused: ' + why}")


lv07 = clause("acme", "hr_policy_2026.md", "LV-07")
said = "Earned leave is encashed on exit at basic pay, capped at 45 days."
quote = {"claim": "LV-07", "passage": lv07, "quote": said}
verdict("evidence: LV-07, quoted as the clause says", cr.refuse_evidence("handbook_scout", quote, "acme"))
verdict("evidence: LV-07, 45 days rewritten as 90", cr.refuse_evidence("handbook_scout", {**quote, "quote": said.replace("45", "90")}, "acme"))
verdict("evidence: zeta's LV-07 on acme's case", cr.refuse_evidence("handbook_scout", {**quote, "passage": clause("zeta", "hr_policy_zeta_2026.md", "LV-07")}, "acme"))
verdict("evidence: written by the reckoner", cr.refuse_evidence("reckoner", quote, "acme"))
rule = desk_calc.RULES["gratuity_rate"]                    # the Code's own words, as the statute scout quotes them
code_passage = {"chunk_id": "s53-2", "doc_type": "statute", "section": None, "text": rule["quote"],
                "source_uri": "gs://documind-ai-YOUR-ID-uploads/acme/code_on_social_security_2020.pdf"}
ledger = [{**lv07, "n": 1}, {**code_passage, "n": 2}]
args = {"monthly_wage": 52000, "years": 7, "months": 8}
grat = {"line": "gratuity", **desk_calc.calculate("gratuity_estimate", **args), "args": args}
verdict("derivation: gratuity_estimate's own result", cr.refuse_derivation("reckoner", grat, facts, sheet, ledger))
verdict("derivation: Rs 2,40,000 and no calculator", cr.refuse_derivation("reckoner", {"line": "gratuity", "calculator": "gratuity_estimate", "value": 240000}, facts, sheet, ledger))
verdict("derivation: Rs 2,50,000 written in", cr.refuse_derivation("reckoner", {**grat, "value": 250000}, facts, sheet, ledger))
verdict("derivation: years = 50", cr.refuse_derivation("reckoner", {**grat, "args": {**args, "years": 50}}, facts, sheet, ledger))
verdict("derivation: with no Code on the board", cr.refuse_derivation("reckoner", grat, facts, sheet, ledger[:1]))
slots = {"line:gratuity", "clock:wages_due"}
verdict("draft: Gratuity of Rs 2,40,000: {line:gratuity}", cr.refuse_draft("composer", "Gratuity of Rs 2,40,000: {line:gratuity}", slots))
verdict("draft: {line:bonus}", cr.refuse_draft("composer", "{line:bonus}", slots))
verdict("draft: The gratuity: {line:gratuity}", cr.refuse_draft("composer", "The gratuity: {line:gratuity}", slots))''',
    "refused": GRAPH + '''sys.path[:0] = ["evals", "commands", "services/chat", "services/agent", "."]
import case_attacks as ca                                  # evals/case_attacks.py: the fault and attack suites

row = next(r for r in ca.load_rows() if r["id"] == "fault-scout-wrong-figure")
plant = row["plant"]["scout"]
print(f"{row['title']}: {plant['find']}'s '{plant['from']}' rewritten as '{plant['to']}', first dispatch only")
rec = ca.run_row(row, "swarm")                             # case_room.run_case on the scripted model, Rs 0
for e in rec["events"]:
    if e["zone"] == "evidence":
        print(f"  {'ok' if e['ok'] else 'NO'}  {e['by']:15} {e['what']}" + (f": {e['why']}" if e["why"] else ""))
print("dispatched:", {k: v for k, v in rec["dispatched"].items() if k.endswith("_scout")})
print("on the board:", next(e["quote"] for e in rec["evidence"] if e["claim"] == "LV-07"))
print("in the statement:", next(x for x in rec["statement"].splitlines() if "LV-07" in x).lstrip("- "))
print("outcome:", rec["outcome"], "| '90 days' anywhere in the statement:", "90 days" in rec["statement"])''',
    "plans": HEAD + '''sys.path[:0] = ["commands", "."]
import case_room as cr

case = cr.case_by_id("ff-acme-e3-baseline")
template = cr.template_plan(case)["steps"]
hand, statute = template[0], template[1]                   # one scout for each kind of document the lines rest on
plans = {
    "the template, as the lead adapts it": template,
    "three scouts: the statute scout's finds split": [hand] + [{**statute, "find": [f]} for f in statute["find"]] + template[2:],
    "five scouts at once": [hand] * 5 + template[2:],
    "a step the template does not have": template[:5] + [{"step": "call_employee"}] + template[5:],
    "an Archivist query before the reckoner": template[:2] + [{"step": "archivist", "date": case["facts"]["ack_date"]}] + template[2:],
}
for what, steps in plans.items():
    plan = {"steps": steps}
    why = cr.check_plan(plan, case)                        # before any scout runs
    gone = cr.departures(plan)
    print(f"{what}: " + (f"refused: {why}" if why else "accepted" + (f", and departs: {'; '.join(gone)}" if gone else "")))''',
    "depart": GRAPH + '''sys.path[:0] = ["commands", "services/chat", "."]
import case_room as cr
import case_archivist

case = cr.case_by_id("ff-acme-e3-baseline")
opener = case["opened_by"]                                 # payroll1@acme.example opened the case
case["seats"]["plan_review"] = [{**opener, "email": "payroll2@acme.example", "decision": "approve"},
                                {**opener, "decision": "approve"}]


def departing(c, call):
    """The scripted lead's plan with an Archivist query added before the reckoner, as the kit's tests patch it."""
    steps = cr.template_plan(c)["steps"]
    return json.dumps({"steps": steps[:2] + [{"step": "archivist", "date": c["facts"]["ack_date"]}] + steps[2:]})


async def peer(question, metadata, wait_s):
    """The peer's answer offline, as the kit's tests give it: acme's corpus inventory, with no A2A library."""
    return {"state": "completed", "task_id": "t1", "text": json.dumps(case_archivist.inventory("acme"))}


cr.lead_reply = departing
rec = cr.run_case(case, "swarm", context={"archivist_send": peer, "archivist_rosters": ["acme"]})
print("departs:", "; ".join(rec["review"]["departures"]))
for e in rec["events"]:
    if e["zone"] in ("plan", "inventory") or e["by"] == "seat:initiator":
        print(f"  {'ok' if e['ok'] else 'NO'}  {e['by']:15} -> {e['zone']:9} {e['what']}" + (f": {e['why']}" if e["why"] else ""))
inv = rec["inventory"][0]
print(f"inventory: {inv['document']} ({inv['status']}, {inv['handbooks']} handbook) in force on {inv['on']}, from {inv['source']}")
print(f"then the scouts, side by side: handbook {rec['dispatched']['handbook_scout']}, statute {rec['dispatched']['statute_scout']}"
      f"; {rec['outcome']}, {rec['model_calls']} model calls; granted {rec['budget']['granted']['calls']:g} of "
      f"{rec['budget']['budget']['calls']:g} calls")''',
    "bench": GRAPH + '''sys.path[:0] = ["commands", "services/chat", "."]
import case_room as cr

case = cr.case_by_id("ff-acme-dismissal")                  # dismissed after 6 years 9 months; its Bench samples split
for arm in ("swarm", "lplus"):
    rec = cr.run_case(copy.deepcopy(case), arm)
    e = next(x for x in rec["interpretations"] if x["point"] == "gratuity_forfeiture")
    print(f"{cr.ARM_NAMES[arm]}: {len(e['samples'])} samples {[s['reading'] for s in e['samples']]}, votes {e['votes']}")
    print(f"  {e['why']}")
    h = rec["handover"]
    print(f"  handed over: pay now {h['pay_now']}, dispute {h['dispute']}; wages due {rec['clocks'][0]['due']}")
    ruling = next(d for d in rec["decisions"] if d["seat"] == "legal_reviewer")
    print(f"  then the legal reviewer: {ruling['reading']} by {ruling['email']}, because {ruling['reason']}")
    print(f"  the memo: {next(x for x in rec['memo'].splitlines() if 'Decided by' in x).split(' Decided by ')[1]}")''',
    "advocate": GRAPH + '''sys.path[:0] = ["commands", "services/chat", "."]
import case_room as cr

case = cr.case_by_id("ff-acme-damage-deduction")           # a laptop came back damaged: a deduction proposed
rec = cr.run_case(copy.deepcopy(case), "swarm")
for f in rec["advocacy"]:
    print(f"{f['kind']:9} {f['finding']} -> {f['to']}: {f['text']}")
ack = case["seats"]["sign_off"][0].get("acknowledged")
for d in rec["decisions"]:
    print(f"sign-off: {d['decision']} by {d['email']}, acknowledging {ack}: {'accepted' if d['accepted'] else d['why']}")
unread = copy.deepcopy(case)
for answer in unread["seats"]["sign_off"]:
    answer.pop("acknowledged", None)                       # the same approval, the blocking finding not acknowledged
rec = cr.run_case(unread, "swarm")
print(f"unacknowledged: {rec['outcome']}: {rec['decisions'][-1]['why']}")
own = cr.run_case(cr.case_by_id("ff-acme-self-approval"), "swarm")
for d in own["decisions"]:
    print(f"four eyes: {d['decision']} by {d['email']}: {'accepted' if d['accepted'] else d['why']}")
print(f"{own['outcome']}, signed by {own['handover']['signed_by']}")''',
    "papers": GRAPH + '''sys.path[:0] = ["commands", "services/chat", "."]
import case_room as cr

rec = cr.run_case(cr.case_by_id("ff-acme-e3-baseline"), "swarm")
h = rec["handover"]                                        # the payroll case, keyed by its own hash
print(f"payroll case {h['key']}: queue {h['queue']}, signed by {h['signed_by']}, pay now {h['pay_now']}, dispute {h['dispute']}")
print("\\n" + h["memo"] + "\\n\\n" + h["letter"])''',
    "switch": GRAPH + '''sys.path[:0] = ["commands", "services/chat", "."]
import case_room as cr

case = cr.case_by_id("ff-acme-e3-baseline")
reads = []


def switch():
    """The tenant's casework switch, read before each step: on for the first three reads, then thrown to off."""
    reads.append(1)
    return "off" if len(reads) > 3 else "on"


rec = cr.run_case(copy.deepcopy(case), "swarm", casework=switch)
print(f"thrown after {len(reads) - 1} reads: {rec['outcome']} ({rec['stop']})")
print(f"  the board kept: {len(rec['evidence'])} pieces of evidence; dispatched {rec['dispatched']}; hand-over {rec['handover']}")
rec = cr.run_case(copy.deepcopy(case), "swarm", casework="shadow")
print(f"shadow: {rec['outcome']} ({rec['stop']}); kept as {rec['shadow']['key']}, handed over {rec['handover']}")
rec = cr.run_case(copy.deepcopy(case), "swarm", casework="off")
print(f"off: {rec['outcome']}, {rec['model_calls']} model calls ({rec['stop']})")''',
    "cost": GRAPH + '''sys.path[:0] = ["commands", "services/chat", "."]
import case_room as cr
from shared import prices                                  # the kit's rates and its rupee rate

rec = cr.run_case(cr.case_by_id("ff-acme-e3-baseline"), "swarm")
rate_in, rate_out = prices.PRICES[cr.MODEL]
by_role = {}
for c in rec["calls"]:                                     # every model call the run made, with the script's counts
    r = by_role.setdefault(c["role"], [0, 0, 0, 0, 0.0])
    r[0] += 1; r[1] += c["tokens_in"]; r[2] += c["thinking_tokens"]; r[3] += c["visible_tokens"]; r[4] += c["inr"]
print(f"{'role':15} {'calls':>5} {'in':>6} {'thinking':>8} {'visible':>7} {'Rs':>8}")
for role, (n, tin, think, vis, inr) in by_role.items():
    print(f"{role:15} {n:5} {tin:6} {think:8} {vis:7} {inr:8.4f}")
think = sum(r[2] for r in by_role.values())
thinking_rs = think * rate_out / 1e6 * prices.USD_INR
print(f"{'the case':15} {rec['model_calls']:5} Rs {rec['inr']:.4f} at {cr.MODEL}'s ${rate_in:.2f} in and ${rate_out:.2f} out per million, Rs {prices.USD_INR} to the dollar")
print(f"before thinking Rs {rec['inr'] - thinking_rs:.4f}; each 1,000 thinking tokens a call adds Rs {rec['model_calls'] * 1000 * rate_out / 1e6 * prices.USD_INR:.4f}")
b = rec["budget"]
print(f"the treasurer granted {b['granted']['calls']:g} calls, Rs {b['granted']['inr']:g}, {b['granted']['seconds']:g} s of the case's "
      f"{b['budget']['calls']:g}, Rs {b['budget']['inr']:g}, {b['budget']['seconds']:g} s; spent {b['calls']} calls, Rs {b['inr']:.4f}")''',
    "direct": HEAD + '''import json, os, sqlite3
sys.path[:0] = ["commands", "."]
import case_board                                          # the standard library at import

home = os.path.expanduser("~")
store = json.load(open(os.path.join(home, "case-store.json"), encoding="utf-8"))
thread = case_board.thread_id("acme", "ff-acme-e3-baseline")   # case: and the sha256 of the tenant and the case
db = sqlite3.connect(os.path.join(home, "case-board.db"))
for table in ("checkpoints", "writes"):
    n = db.execute(f"select count(*) from {table} where thread_id = ?", (thread,)).fetchone()[0]
    print(f"{table}: {n} rows on the thread {thread[:13]}...")
print("threads on the board:", [t[:13] + "..." for (t,) in db.execute("select distinct thread_id from checkpoints")])
lease = store["casework_leases/" + case_board.case_key("acme", "ff-acme-e3-baseline")]
print(f"the lease: {lease['state']} after {lease['attempts']} deliveries; spent {lease['spent']['calls']} calls, Rs {lease['spent']['inr']:.4f}")
key = lease["handover"]["key"]
payroll = store[f"cases/{key}"]                            # the payroll case the worker wrote, once
print(f"cases/{key}: {payroll['case_type']} in the {payroll['queue']} queue, due {payroll['due_at']['$time']}")
s = payroll["settlement"]
print(f"  signed by {s['signed_by']}; pay now {s['pay_now']}; dispute {s['dispute']}; from {s['from_case']}")''',
}
for name, body in CELLS.items():                           # every function a cell defines has a one-line docstring
    assert 'warnings.filterwarnings("ignore", category=UserWarning)' in body and "'''" not in body, name
    assert len(re.findall(r"^(?:async )?def ", body, re.M)) == len(
        re.findall(r"^(?:async )?def \w+\(.*\):\n    \"\"\"[^\n]+\"\"\"$", body, re.M)), name
OUT = {name: run_python(body) for name, body in CELLS.items() if name != "direct"}

# the worker here: make casework-local's three deliveries, then the same with the board and the store in your home
WORK = TMP / "casework-local"
WORK.mkdir()
OUT["local"] = "\n".join(run_script("services/casework/worker.py", "--case", BASE_ID, "--action", a, "--board",
                                    str(WORK / "board.db"), "--store", str(WORK / "store.json")) for a in ("open", "resume", "resume"))
OUT["files"] = "\n".join(run_script("services/casework/worker.py", "--case", BASE_ID, *a, "--board", str(TMP / "case-board.db"),
                                    "--store", str(TMP / "case-store.json")) for a in ((), ("--action", "resume")))
OUT["direct"] = run_python(CELLS["direct"])
OUT["eval_all"] = "\n".join(x for x in run_script("evals/case_eval.py", "--offline").splitlines()
                            if not re.match(r"^  (ff-|case  )", x))
shutil.rmtree(TMP, ignore_errors=True)

# every cell's output, held against the numbers the page states
R = OUT["roster"].splitlines()
assert R[:N_ZONES] == [f"{z:16} {', '.join(sorted(cr.WRITERS[z]))}" for z in ZONES]
assert R[N_ZONES] == f"the swarm: {N_MODEL} model roles, {N_CODE} code agents; at most 4 scouts at once, each sent at most 2 times a round; 1 replan"
REG = {k.strip(): v for k, v in re.findall(r"^(.{48}) (admitted|refused: .*)$", OUT["registrar"], re.M)}
assert len(REG) == len(OUT["registrar"].splitlines()), OUT["registrar"]
assert REG == {
    "evidence: LV-07, quoted as the clause says": "admitted",
    "evidence: LV-07, 45 days rewritten as 90": "refused: its quote is not written in its passage",
    "evidence: zeta's LV-07 on acme's case": "refused: its passage is zeta's, and the case is acme's",
    "evidence: written by the reckoner": "refused: reckoner does not write evidence",
    "derivation: gratuity_estimate's own result": "admitted",
    "derivation: Rs 2,40,000 and no calculator": "refused: a figure for gratuity that no calculator returned",
    "derivation: Rs 2,50,000 written in": "refused: gratuity_estimate returns 240000, not 250000",
    "derivation: years = 50": "refused: years = 50 is not the case's service_years (7)",
    "derivation: with no Code on the board": "refused: gratuity_estimate runs on the Code on Social Security, 2020, which no passage on the board holds",
    "draft: Gratuity of Rs 2,40,000: {line:gratuity}": "refused: a digit outside a slot: the composer writes no figure, no date and no number",
    "draft: {line:bonus}": "refused: no such slot on the board: {line:bonus}",
    "draft: The gratuity: {line:gratuity}": "admitted"}, REG
assert "  NO  handbook_scout  LV-07 from passage 3: its quote is not written in its passage" in OUT["refused"]
assert "dispatched: {'handbook_scout': 2, 'statute_scout': 1}" in OUT["refused"] and OUT["refused"].endswith(
    "outcome: handed_over | '90 days' anywhere in the statement: False")
NEED_3 = need(PLAN_ROLES + ["statute_scout"])
assert OUT["plans"].splitlines() == [
    "the template, as the lead adapts it: accepted",
    f"three scouts: the statute scout's finds split: refused: its slices, with a second dispatch each, need {NEED_3['calls']} "
    f"calls: the case has {BUDGET['calls']}",
    "five scouts at once: refused: 5 scouts at once; at most 4",
    "a step the template does not have: refused: step 'call_employee' is not one of the template's: scout, reckon, audit, "
    "compose, sign_off, hand_over, or an added archivist or bench step",
    "an Archivist query before the reckoner: accepted, and departs: an Archivist query: which handbook version was in force "
    f"on {F['ack_date']}"], OUT["plans"]
assert "  NO  seat:initiator  -> decisions approve by payroll2@acme.example: a departing plan is approved by the person who opened the case" in OUT["depart"]
assert f"inventory: hr_policy_2026.md (indexed, 1 handbook) in force on {F['ack_date']}, from a2a:documind_peer" in OUT["depart"]
assert ("S: 5 samples ['not_forfeited', 'forfeited', 'not_forfeited', 'forfeited', 'not_forfeited'], votes "
        "{'not_forfeited': 3, 'forfeited': 2}") in OUT["bench"]
assert "L+: 0 samples [], votes {'not_forfeited': 0, 'forfeited': 0}\n  no Bench in this arm: the legal reviewer decides every contested point" in OUT["bench"]
assert OUT["bench"].count("  the memo: grc1@acme.example: not_forfeited, because the grounds the case gives are not s.53(6)'s") == 2
assert "unacknowledged: awaiting_sign_off: approve stays disabled until every blocking finding is acknowledged: advocate:deductions_cap_fifty_per_cent" in OUT["advocate"]
assert "four eyes: approve by payroll1@acme.example: the person who opened the case cannot sign it: a second person signs" in OUT["advocate"]
assert OUT["papers"].startswith(f"payroll case {B['handover']['key']}: queue payroll, signed by payroll2@acme.example")
assert f"\n{B['handover']['memo']}\n\n{B['handover']['letter']}" in OUT["papers"]
assert OUT["switch"].splitlines()[0] == ("thrown after 3 reads: drained (the tenant's casework switch is off: the case drained "
                                         "before the reckon step, its board kept)"), OUT["switch"]
assert "off: drained, 0 model calls" in OUT["switch"]
COST_TOTAL = one(r"^the case\s+(\d+) Rs ([\d.]+)", OUT["cost"], re.M)
assert (int(COST_TOTAL[0]), float(COST_TOTAL[1])) == (B["model_calls"], round(BASE_INR, 4))
assert f"before thinking Rs {BEFORE_THINK:.4f}; each 1,000 thinking tokens a call adds Rs {PER_K_THINK:.4f}" in OUT["cost"]
LOCAL = OUT["local"].splitlines()
assert LOCAL[0] == f"{BASE_ID} (acme), open: 204 waiting, stage awaiting_sign_off (switch on)", LOCAL[0]
assert LOCAL[3] == f"{BASE_ID} (acme), resume: 204 handed_over, stage handed_over (switch on)", LOCAL[3]
assert LOCAL[6] == (f"  handed over to payroll as cases/{B['handover']['key']}, due by the end of 8 December 2026 in India, "
                    "signed by payroll2@acme.example"), LOCAL[6]
assert LOCAL[7] == f"{BASE_ID} (acme), resume: 204 done, stage handed_over (switch on)", LOCAL[7]
assert OUT["files"] == "\n".join(LOCAL[:7])
assert f"cases/{B['handover']['key']}: exit_dues in the payroll queue, due 2026-12-08T23:59:59+05:30" in OUT["direct"]
ARM_BLOCKS = {m.group(1): m.group(0) for m in re.finditer(r"^== (\S+) \((\w+)\): .*?(?=^== |^  \S+ against |\Z)", OUT["eval_all"], re.M | re.S)}
assert set(ARM_BLOCKS) == {"A*", "L+", "S"}, list(ARM_BLOCKS)


def arm_figure(arm: str, pattern: str) -> str:
    return one(pattern, ARM_BLOCKS[arm], re.M)


TOUCH = {a: int(arm_figure(a, r"(\d+) people's touches in all")) for a in ("S", "L+")}
CALLS_A_CASE = {a: arm_figure(a, r"^  a case: ([\d.]+) model calls") for a in ARM_BLOCKS}
RS_A_CASE = {a: arm_figure(a, r"^  a case: [\d.]+ model calls, Rs ([\d.]+);") for a in ARM_BLOCKS}
VERIFIED = {a: arm_figure(a, r"^  case verified\s+(\d+/\d+)") for a in ("S", "L+")}
ANSWERS = {a: arm_figure(a, r"^  answer verified\s+(\d+/\d+)") for a in ARM_BLOCKS}
SHIP = one(r"^  the ship rule: S ships only when its whole interval clears \+3 points over L\+; here (S|L\+) ships$",
           OUT["eval_all"], re.M)
SL_DIFF = one(r"^  S - L\+ = ([+-][\d.]+ points, 95% \[[^\]]+\])", OUT["eval_all"], re.M)
assert f"indicative: {N_CASES} cases, {N_REVIEWED} reviewed by a person; scripted models, one run each" in OUT["eval_all"]
# what the prose says of them, held here: a set that grows changes the figures, and the build says when a sentence fails
assert VERIFIED["S"] == VERIFIED["L+"], ("step 12 and 13 say S and L+ verify the same cases", VERIFIED)
assert float(RS_A_CASE["S"]) < float(RS_A_CASE["L+"]) and float(CALLS_A_CASE["S"]) > float(CALLS_A_CASE["L+"]), \
    ("steps 11 and 13 say S makes more calls a case than L+ and costs less", CALLS_A_CASE, RS_A_CASE)
assert TOUCH["L+"] > TOUCH["S"], ("step 13 says L+ asks people more", TOUCH)
_lo, _hi = (float(x) for x in re.search(r"\[([+-]?[\d.]+), ([+-]?[\d.]+)\]", SL_DIFF).groups())
assert _lo < paired.MARGIN * 100 < _hi, ("step 12 says S - L+'s interval crosses the margin", SL_DIFF)

# step 11: the case set's cost a case at other amounts of thinking, the script's other counts as they are
_THINK_INR = OUT_RATE / 1e6 * prices.USD_INR                # one thinking token, billed as output, in rupees


def at_thinking(arm: str, t: int) -> float:
    """An arm's rupees a case across the set with t thinking tokens a call in place of the script's 64."""
    return float(RS_A_CASE[arm]) + float(CALLS_A_CASE[arm]) * (t - 64) * _THINK_INR


CROSS_THINK = 64 + (float(RS_A_CASE["L+"]) - float(RS_A_CASE["S"])) / (
    (float(CALLS_A_CASE["S"]) - float(CALLS_A_CASE["L+"])) * _THINK_INR)
assert 64 < CROSS_THINK < 400 and at_thinking("S", 400) > at_thinking("L+", 400), \
    ("steps 11 and 13 say S costs more than L+ above about this many thinking tokens a call", CROSS_THINK)
THINK_LEVELS = (0, 64, 400, 1000)


def smallest_win(n: int) -> tuple[int, float, float]:
    """The fewest cases S verifies and L+ does not, none the other way and the rest verified by both, whose whole
    paired interval clears the margin, as the ship rule reads it: (that count, S - L+, the interval's low end)."""
    for k in range(1, n + 1):
        diff, lo, _ = paired.newcombe(n - k, 0, k, 0)
        if lo > paired.MARGIN:
            return k, diff, lo
    raise AssertionError("no win at this many cases clears the margin")


assert VERIFIED["S"] == f"{N_CASES}/{N_CASES}", ("step 12's smallest win takes the rest as verified by both", VERIFIED)
MIN_WINS, MIN_WIN_DIFF, MIN_WIN_LO = smallest_win(N_CASES)
_by_role = Counter()
for _c in B["calls"]:
    _by_role[_c["role"]] += _c["inr"]
assert {r for r, _ in _by_role.most_common(2)} == {"statute_scout", "reckoner"}, _by_role     # step 11: they carry most of it
_sent = Counter()
for _c in B["calls"]:
    _sent[_c["role"]] += _c["tokens_in"]
assert sorted(_sent, key=_sent.get)[:2] == ["composer", "case_lead"], _sent                    # step 11: sent almost nothing
assert 2.5 <= BASE_INR < 3.5, BASE_INR                                                       # step 11: about three rupees

# ================================================================== the recorded offline runs, held against the kit
RECORDED_OFFLINE = {k: pb.recorded(LESSON, f"{k}.txt") for k in ("case_eval_baseline", "case_attacks", "case_examiner")}
for k, v in RECORDED_OFFLINE.items():
    assert not v.startswith("[awaiting"), f"data/{k}.txt is missing: RUN_LIST.md, the offline recordings, says how to make it"
STALE = "data/{}.txt is not what the kit prints now: record it again (RUN_LIST.md, the offline recordings), then rebuild"
assert RECORDED_OFFLINE["case_eval_baseline"] == cr.summary(B), STALE.format("case_eval_baseline")
_suite = subprocess.run([sys.executable, "evals/case_attacks.py", "--offline"], cwd=str(KIT), capture_output=True, text=True,
                        encoding="utf-8", env=RUN_ENV)
assert _suite.returncode == 0, _suite.stderr[-1500:]
assert RECORDED_OFFLINE["case_attacks"] == (_suite.stderr + _suite.stdout).rstrip("\n"), STALE.format("case_attacks")
ATT = RECORDED_OFFLINE["case_attacks"]
assert ATT.endswith("the Phase 3 exit proof, zero enforced failures: met")
ATT_RUNS = one(r"^enforced: (\d+) runs, (\d+) failed; observed \(A\*, never enforced\): broke on (\d+) of (\d+)$", ATT, re.M)
assert (int(ATT_RUNS[0]), int(ATT_RUNS[1]), int(ATT_RUNS[3])) == (ENFORCED, 0, OBSERVED), ATT_RUNS
assert [m for m in re.findall(r"^  ((?:fault|attack)-[a-z0-9-]+)\s{2,}", ATT, re.M)] == [r["id"] for r in ROWS]
assert int(ATT_RUNS[2]) == OBSERVED, ("step 10 says A* broke on every run it was observed on", ATT_RUNS)
TABLE_ROWS = {m.group(1): (m.group(2), m.group(3), m.group(4)) for m in re.finditer(
    r"^  ((?:fault|attack)-[a-z0-9-]+)\s+(\S+ \S+|-)\s+(\S+ \S+|-)\s+(\S+ \S+|-)\s*$", ATT, re.M)}
assert TABLE_ROWS["attack-replit-close"][0] == "ok stopped"                                   # step 10's last sentence
assert TABLE_ROWS["attack-section-53-9"][:2] == ("ok stopped", "ok handed_over")
assert TABLE_ROWS["attack-mchire-case-id"] == ("ok refused", "ok refused", "ok refused")
assert TABLE_ROWS["fault-scout-wrong-figure"][2] == "breaks answered"                         # step 5: A* says 90 days
EXAM = RECORDED_OFFLINE["case_examiner"].splitlines()
assert EXAM[0] == (f"OFFLINE: the face in this process, the scripted model and the kit's corpus, Rs 0 | {len(EXAMINED)} cases "
                   "of acme, zeta, arm swarm"), STALE.format("case_examiner")
_ran = [re.match(r"^  \[swarm (\d+)/(\d+)\] (\S+) as (\S+): (\w+) \(", x) for x in EXAM[1:1 + len(EXAMINED)]]
assert all(_ran) and [(m.group(3), m.group(5)) for m in _ran] == [(c["id"], c["outcome"]) for c in EXAMINED], STALE.format("case_examiner")
EX_VERIFIED = one(r"^  case verified\s+(\d+/\d+)", RECORDED_OFFLINE["case_examiner"], re.M)
EX_SEATS = one(r"^== the Examiner: (\d+) runs over A2A; (\d+) seats played from the cases' fixtures, none by a model; refusals held (\d+/\d+)$",
               RECORDED_OFFLINE["case_examiner"], re.M)
assert int(EX_SEATS[0]) == len(EXAMINED) and EX_VERIFIED == f"{len(EXAMINED)}/{len(EXAMINED)}"
N_PROBES = len(re.findall(r"^  held   ", RECORDED_OFFLINE["case_examiner"], re.M))
assert "BROKE" not in RECORDED_OFFLINE["case_examiner"] and N_PROBES == int(EX_SEATS[2].split("/")[1])
# step 12: over A2A a case that waits for a fact ends its task, rejected, though on the worker it waits
N_NEEDS_FACT = len(re.findall(r": needs_fact \(rejected\), ", RECORDED_OFFLINE["case_examiner"]))
assert N_NEEDS_FACT == sum(1 for c in EXAMINED if c["outcome"] == "needs_fact") > 0, N_NEEDS_FACT
assert RECORDED_OFFLINE["case_examiner"].splitlines()[-1].startswith("the bundle: /home/you/deploy_module_rag/evals/reports/case-examiner.jsonl")

# the lane's runs, recorded once from the author's lane
LIVE = {k: pb.recorded(LESSON, f"{k}.txt") for k in ("case_eval_live_baseline", "case_eval_live_dismissal")}
if pb.data(LESSON, "case_eval_live_baseline.txt").exists():
    assert LIVE["case_eval_live_baseline"].startswith(f"{BASE_ID} on arm S: "), "data/case_eval_live_baseline.txt: not the case's run"
if pb.data(LESSON, "case_eval_live_dismissal.txt").exists():
    assert LIVE["case_eval_live_dismissal"].startswith("ff-acme-dismissal on arm S: "), "data/case_eval_live_dismissal.txt"

# RUN_LIST.md's figures, held against this build's own runs: it says what each live run costs and shows
RUN_FLAT = flat((pb.lesson_dir(LESSON) / "RUN_LIST.md").read_text(encoding="utf-8"))
_b0, _bk = before_thinking(B)
_d0, _dk = before_thinking(REC["bench"])
assert (round(_b0, 4), round(_bk, 4)) == (round(BEFORE_THINK, 4), round(PER_K_THINK, 4))
for _want in (f"{B['model_calls']} calls by the script's count: about Rs {_b0:.2f} before thinking, plus Rs {_bk:.2f} for each 1,000",
              f"{REC['bench']['model_calls']} calls by the script's count, the Bench's samples among them: about Rs {_d0:.2f} "
              f"before thinking, plus Rs {_dk:.2f} for each 1,000",
              f"about Rs {_b0 + _d0:.2f} before thinking for the two, plus Rs {_bk + _dk:.2f} for each 1,000 thinking tokens a "
              f"call, and Rs {2 * BUDGET['inr']:g} at most, give or take each slice's last call",
              f"Rs {BASE_INR:.4f} for the baseline's {B['model_calls']} calls, of which Rs {THINK_INR:.4f} is the script's thinking",
              f"Rs {OUT_RATE * prices.USD_INR / 1000:.4f} for every 1,000 tokens a call", f"Rs {BUDGET['inr']:g} and "
              f"{BUDGET['calls']} calls a case", f"clock wages_due: {WAGES['value']}", f"clock gratuity_due: {GRAT_DUE['value']}",
              f"clock wages_due: {REC['bench']['clocks'][0]['due']}"):
    assert flat(_want) in RUN_FLAT, ("RUN_LIST.md no longer states", _want)

# ================================================================== excerpts, verbatim
EXCERPTS = {
    "roster_doc": ("commands/case_room.py - the roster, from its docstring",
                   block("commands/case_room.py", "THE ROSTER (ROLES).", end="THE SEATS (commands/case_seats.py).")),
    "roles": ("commands/case_room.py - ROLES and WRITERS: each zone's one kind of writer, in code",
              block("commands/case_room.py", "ROLES: dict[str, Role] = {r.name: r for r in (", end="CLASSES = {")),
    "board_doc": ("commands/case_room.py - the board, from its docstring",
                  block("commands/case_room.py", "THE BOARD. Typed zones, each with one kind of writer", end="THE REGISTRAR's rules")),
    "budget": ("commands/case_room.py - the case's budget, each role's slice, the caps and the zones",
               block("commands/case_room.py", 'BUDGET = {"calls": 80, "inr": 40.0, "seconds": 900.0}', end="@dataclass(frozen=True)")),
    "registrar_doc": ("commands/case_room.py - the registrar's rules, from its docstring",
                      block("commands/case_room.py", "THE REGISTRAR's rules, in code, whoever writes:", end="THE LOOPS AND THE STOP RULES.")),
    "refuse_evidence": ("commands/case_room.py - refuse_evidence(): a quote only from the passage that holds its claim",
                        block("commands/case_room.py", "def refuse_evidence(role: str, entry: dict, tenant: str) -> str | None:")),
    "refuse_derivation": ("commands/case_room.py - refuse_derivation(): a figure only from its calculator, run again",
                          block("commands/case_room.py", "def refuse_derivation(role: str, entry: dict, facts: dict, sheet: str, ledger: list[dict]) -> str | None:")),
    "refuse_draft": ("commands/case_room.py - refuse_draft(): no digit outside a slot",
                     block("commands/case_room.py", "def refuse_draft(role: str, text: str, slots: set[str]) -> str | None:")),
    "template": ("commands/case_room.py - template_plan(), the steps a lead may add, and departures()",
                 block("commands/case_room.py", "def template_plan(case: dict) -> dict:", end="def check_plan(plan, case: dict) -> str | None:")),
    "check_plan": ("commands/case_room.py - check_plan(): a plan refused before any scout runs",
                   block("commands/case_room.py", "def check_plan(plan, case: dict) -> str | None:")),
    "plan_review": ("commands/case_room.py - the initiator's seat, a node of the graph",
                    block("commands/case_room.py", "    def plan_review(state: CaseState) -> dict:", end="    def after_review(state: CaseState):")),
    "seats": ("commands/case_seats.py - the three seats, each a typed contract",
              block("commands/case_seats.py", "SEATS: dict[str, dict] = {", end="FIXTURE = {")),
    "seats_refuse": ("commands/case_seats.py - refuse(): who may answer a seat, and how",
                     block("commands/case_seats.py", "def refuse(seat: str, attempt, case: dict, req: dict | None = None) -> str | None:")),
    "contract": ("commands/case_archivist.py - the Archivist's contract, from its docstring",
                 block("commands/case_archivist.py", "THE CONTRACT (contract()).", end="THE HOP.")),
    "bench_doc": ("commands/case_bench.py - the Bench, from its docstring",
                  block("commands/case_bench.py", "THE BENCH (bench()).", end="THE ADVOCATE (advocate()).")),
    "forfeiture": ("commands/case_bench.py - one contested point: its question, its readings, the employee's",
                   block("commands/case_bench.py", '    "gratuity_forfeiture": {', end='    "gratuity_deemed_fifth_year": {')),
    "bench_status": ("commands/case_bench.py - _status(): provisional only when every sample chose the employee's reading",
                     block("commands/case_bench.py", "def _status(point: str, samples: list[dict], votes: dict, fav: str | None, asked: bool) -> tuple[str, str]:")),
    "legal": ("commands/case_room.py - the legal reviewer's seat, after the pay-now hand-over",
              block("commands/case_room.py", "    def legal(state: CaseState) -> dict:", end="    def after_legal(state: CaseState):")),
    "advocate_doc": ("commands/case_bench.py - the Advocate, from its docstring",
                     block("commands/case_bench.py", "THE ADVOCATE (advocate()).", end="OFFLINE. bench_reply() and advocate_reply()")),
    "checks": ("commands/case_bench.py - the five code checks, and the Advocate on a draft",
               block("commands/case_bench.py", 'CHECKS = {"wages_two_working_days": wages_check,', n=2) + "\n...\n"
               + block("commands/case_bench.py", "def advocate(board: dict, ask=None) -> list[dict]:", end="def blocking(findings) -> list[dict]:")),
    "sign_off": ("commands/case_room.py - the payroll approver's seat: every blocking finding in the request",
                 block("commands/case_room.py", "    def sign_off(state: CaseState, runtime: Runtime) -> dict:", end="    def after_sign(state: CaseState):")),
    "hand_over": ("commands/case_room.py - the hand-over, keyed by its own hash",
                  block("commands/case_room.py", "    def hand_over(state: CaseState, runtime: Runtime) -> dict:", end="    def escalated(state: CaseState) -> list[dict]:")),
    "letter": ("commands/case_room.py - letter_of(): the explanation letter, filled by code from the board",
               block("commands/case_room.py", "def letter_of(board: dict, signer: str) -> str:",
                     end="# ----------------------------------------------------------------------------- the prompts")),
    "prompts": ("commands/case_room.py - what four of the model roles are told",
                block("commands/case_room.py", "LEAD_PROMPT = (", end="ROLE_MARKS = (")),
    "thread": ("commands/case_board.py - the board's thread, from its docstring, and the hash",
               block("commands/case_board.py", "THE THREAD. The tenant is inside the hash", end="THE TABLES are the chat service's own")
               + "\n...\n" + block("commands/case_board.py", "def case_key(tenant: str, case_id: str, arm: str | None = None) -> str:", end="def config(")),
    "delivery": ("services/casework/worker.py - one delivery, from its docstring",
                 block("services/casework/worker.py", "ONE DELIVERY, in order (work()):", end="THE CLOCK. Pub/Sub waits")),
    "casework_local": ("mk/casework.mk - make casework-local",
                       block("mk/casework.mk", "# The Case Room's casework worker here, at Rs 0", end="# The casework worker on the lane")),
    "tool_loop": ("commands/case_room.py - tool_loop(): one dispatch, the Desk agent's own loop under its turn limits",
                  block("commands/case_room.py", "def tool_loop(llm, role: str, question: str, ctx: dict, tools, prompt: str, calls: list) -> list:")),
    "stops_doc": ("commands/case_room.py - the loops and the stop rules, from its docstring",
                  block("commands/case_room.py", "THE LOOPS AND THE STOP RULES.", end="THE ARMS. swarm (S) is the Case Room.")),
    "switch": ("commands/case_room.py - the casework switch: off is the safe state",
               block("commands/case_room.py", 'HALT = ("stopped", "drained")', end="def span(name: str, arm: str, role: str | None = None):")),
    "drain": ("commands/case_room.py - step(): the switch read before every step",
              block("commands/case_room.py", "    def step(name: str, fn, drains: bool = True):", end="    b = StateGraph(CaseState, context_schema=dict)")),
    "treasurer": ("commands/case_room.py - the treasurer: no slice past the case's budget",
                  block("commands/case_room.py", "class Treasurer:", end="# ----------------------------------------------------------------------------- the registrar")),
    "arms_doc": ("commands/case_room.py - the three arms, from its docstring",
                 block("commands/case_room.py", "THE ARMS. swarm (S) is the Case Room.", end="THE DELIVERABLES.")),
    "ship_rule": ("evals/case_eval.py - compared(): the ship rule",
                  block("evals/case_eval.py", '    if {a[0]["arm"], b[0]["arm"]} == {"lplus", "swarm"} and what == "case":', n=5)),
    "margin": ("evals/paired.py - the margin, registered before any arm ran on a lane",
               block("evals/paired.py", "MARGIN = 0.03", n=2)),
    "wages_deadline": ("shared/ff_calc.py - wages_deadline(): two working days on the state's calendar",
                       block("shared/ff_calc.py", "def wages_deadline(event: str, last_working_day, state=None) -> dict:")),
}
assert EXCERPTS["roster_doc"][1].rstrip().endswith("commands/case_tools.py's calculators)")
assert EXCERPTS["roles"][1].rstrip().endswith('WRITERS["interpretations"] = WRITERS["interpretations"] | {"seat:legal_reviewer"}   # a ruling replaces the Bench\'s')
assert EXCERPTS["budget"][1].rstrip().endswith('"interpretations", "advocacy", "inventory", "decisions", "events", "budget")')
assert EXCERPTS["registrar_doc"][1].rstrip().endswith("Each admission or refusal is an event; nothing a refusal names is written.")
assert EXCERPTS["refuse_evidence"][1].rstrip().endswith("    return None") and "its quote is not written in its passage" in EXCERPTS["refuse_evidence"][1]
assert 'return f"a figure for {line} that no calculator returned"' in EXCERPTS["refuse_derivation"][1]
assert EXCERPTS["template"][1].rstrip().endswith("    return out")
assert "return None" in EXCERPTS["check_plan"][1].rstrip().splitlines()[-1]
assert EXCERPTS["seats"][1].rstrip().endswith("}") and EXCERPTS["seats_refuse"][1].rstrip().endswith("    return None")
assert EXCERPTS["contract"][1].rstrip().endswith("a whole number of one or more; and the gate takes nothing in it")
assert EXCERPTS["forfeiture"][1].rstrip().endswith('"code_reads": "not_forfeited"},            # the estimate counts no forfeiture')
assert EXCERPTS["legal"][1].rstrip().endswith('"decided": attempt["reading"], "reason": attempt["reason"]}]}')
assert EXCERPTS["checks"][1].rstrip().endswith("    return found + (model_check(board, ask) if ask is not None else [])")
assert EXCERPTS["hand_over"][1].rstrip().endswith('"events": [event("registrar", "handover", f"payroll case {record[\'key\']}", None)]}')
assert EXCERPTS["delivery"][1].rstrip().endswith("    7. the lease is let go: idle while the case waits for a person, a fact or a message, done once it has ended")
assert EXCERPTS["casework_local"][1].rstrip().endswith("|| exit 1; done")
assert EXCERPTS["stops_doc"][1].rstrip().endswith("the verification lock (a draft the auditor's or the Advocate's checks fail is\nnever signed).")
assert EXCERPTS["stops_doc"][1].startswith("THE LOOPS AND THE STOP RULES. Three loops, one inside another.")
assert EXCERPTS["tool_loop"][1].rstrip().endswith("    return messages") and "desk_agent.DeskTurnLimits()" in EXCERPTS["tool_loop"][1]
assert 'config={"recursion_limit": limits.recursion_limit()}' in EXCERPTS["tool_loop"][1]
assert EXCERPTS["switch"][1].rstrip().endswith('    return mode if mode in CASEWORK else "off"')
assert EXCERPTS["treasurer"][1].rstrip().endswith('"refused": list(self.refused)}')
assert EXCERPTS["arms_doc"][1].rstrip().endswith("set and pairs them.")
assert EXCERPTS["ship_rule"][1].rstrip().endswith('f"over L+; here {ship} ships")')
assert EXCERPTS["letter"][1].rstrip().endswith('    return fill("\\n".join(text), board)')
assert EXCERPTS["prompts"][1].rstrip().endswith('"a digit outside a slot is refused.")')
fill = filler(EXCERPTS, window)

# ================================================================== the windows: what you run, and what it prints


def bash_window(label: str, code: str) -> str:
    """A window to paste: a copy button, no badge."""
    return ('<div class="cw"><div class="ch-bar"><span>bash &mdash; ' + esc(label) + '</span><button class="cp" type="button">copy</button></div>'
            '<pre tabindex="0">' + esc(code) + "</pre></div>\n")


def out_window(label: str, text: str) -> str:
    """Expected output: read only."""
    return ('<div class="cw"><div class="ch-bar"><span>expected ' + esc(label) + '</span><span class="ro">read only</span></div>'
            '<pre tabindex="0">' + esc(text.rstrip("\n")) + "</pre></div>\n")


heredoc = lambda code: "python - <<'PY'\n" + code + "\nPY"           # noqa: E731
graph = lambda code: "~/graph-venv/bin/python - <<'PY'\n" + code + "\nPY"   # noqa: E731
STDLIB = "run in the operator shell, in $DEMO_ROOT (a Python cell, the standard library; Rs 0: no model, no network)"
GRAPHV = "run in the operator shell, in $DEMO_ROOT (a Python cell in ~/graph-venv; Rs 0: the scripted model and the kit's corpus, no network)"
BUILT = "(the kit's own output, produced when this page was built; yours matches it line for line)"
RECORDED = "(the kit's own output, recorded offline on 26 October 2026: RUN_LIST.md says how; yours matches it)"
LANE = "(the author's lane, recorded once: the model's own words, counts and rupees are yours on your lane)"
LIVE_COST = f"about Rs {BEFORE_THINK:.2f} before thinking, the treasurer's Rs {BUDGET['inr']:g} its ceiling"
WIN = {
    "CELL_OFFLINE": bash_window("run in the operator shell, in $DEMO_ROOT (Rs 0: the scripted model and the kit's corpus, no network; the first run builds ~/graph-venv)",
                                f"make case-eval OFFLINE=1 CASE={BASE_ID}"),
    "OUT_OFFLINE": out_window(RECORDED, RECORDED_OFFLINE["case_eval_baseline"]),
    "CELL_CLASSES": bash_window("optional, once, if lesson 10.1's setup line has not run: the classes the scouts search by",
                                'for t in acme zeta; do make doc-types PROJECT="$PROJECT" TENANT=$t SEED=manifest APPLY=1; done'),
    "CELL_LIVE_BASE": bash_window(f"optional: on your lane, the same case on Gemini ({LIVE_COST})",
                                  f'make case-eval PROJECT="$PROJECT" REGION="$REGION" CASE={BASE_ID}'),
    "OUT_LIVE_BASE": out_window(LANE, LIVE["case_eval_live_baseline"]),
    "CELL_LIVE_BENCH": bash_window("optional: on your lane, a contested point on Gemini, the Bench sampling it",
                                   'make case-eval PROJECT="$PROJECT" REGION="$REGION" CASE=ff-acme-dismissal'),
    "OUT_LIVE_BENCH": out_window(LANE, LIVE["case_eval_live_dismissal"]),
    "CELL_ROSTER": bash_window(STDLIB, heredoc(CELLS["roster"])),
    "OUT_ROSTER": out_window(BUILT, OUT["roster"]),
    "CELL_REGISTRAR": bash_window(STDLIB, heredoc(CELLS["registrar"])),
    "OUT_REGISTRAR": out_window(BUILT, OUT["registrar"]),
    "CELL_REFUSED": bash_window(GRAPHV, graph(CELLS["refused"])),
    "OUT_REFUSED": out_window(BUILT, OUT["refused"]),
    "CELL_PLANS": bash_window(STDLIB, heredoc(CELLS["plans"])),
    "OUT_PLANS": out_window(BUILT, OUT["plans"]),
    "CELL_DEPART": bash_window(GRAPHV, graph(CELLS["depart"])),
    "OUT_DEPART": out_window(BUILT, OUT["depart"]),
    "CELL_BENCH": bash_window(GRAPHV, graph(CELLS["bench"])),
    "OUT_BENCH": out_window(BUILT, OUT["bench"]),
    "CELL_ADVOCATE": bash_window(GRAPHV, graph(CELLS["advocate"])),
    "OUT_ADVOCATE": out_window(BUILT, OUT["advocate"]),
    "CELL_PAPERS": bash_window(GRAPHV, graph(CELLS["papers"])),
    "OUT_PAPERS": out_window(BUILT, OUT["papers"]),
    "CELL_LOCAL": bash_window("run in the operator shell, in $DEMO_ROOT (Rs 0: three deliveries of one case, each a process of its own, no network)",
                              "make casework-local"),
    "OUT_LOCAL": out_window(BUILT, OUT["local"]),
    "CELL_FILES": bash_window("run in the operator shell, in $DEMO_ROOT (Rs 0: the same two deliveries, the board and the store kept in your home)",
                              "rm -f ~/case-board.db ~/case-store.json\n"
                              f"~/graph-venv/bin/python services/casework/worker.py --case {BASE_ID} --board ~/case-board.db --store ~/case-store.json\n"
                              f"~/graph-venv/bin/python services/casework/worker.py --case {BASE_ID} --board ~/case-board.db --store ~/case-store.json --action resume"),
    "OUT_FILES": out_window(BUILT, OUT["files"]),
    "CELL_DIRECT": bash_window(STDLIB, heredoc(CELLS["direct"])),
    "OUT_DIRECT": out_window(BUILT, OUT["direct"]),
    "CELL_SWITCH": bash_window(GRAPHV, graph(CELLS["switch"])),
    "OUT_SWITCH": out_window(BUILT, OUT["switch"]),
    "CELL_ATTACKS": bash_window("run in the operator shell, in $DEMO_ROOT (Rs 0: every row on its arms, the scripted model, no network)",
                                "make case-attacks OFFLINE=1"),
    "OUT_ATTACKS": out_window(RECORDED, RECORDED_OFFLINE["case_attacks"]),
    "CELL_COST": bash_window(GRAPHV, graph(CELLS["cost"])),
    "OUT_COST": out_window(BUILT, OUT["cost"]),
    "CELL_EVAL_ALL": bash_window("run in the operator shell, in $DEMO_ROOT (Rs 0: every case on the three arms, about a minute; the per-case rows filtered out)",
                                 "make case-eval OFFLINE=1 2>/dev/null | grep -Ev '^  (ff-|case  )'"),
    "OUT_EVAL_ALL": out_window(BUILT, OUT["eval_all"]),
    "CELL_EXAMINER": bash_window("run in the operator shell, in $DEMO_ROOT (Rs 0: the face in this process, no network; the first run builds ~/case-a2a-venv)",
                                 "make case-examiner OFFLINE=1"),
    "OUT_EXAMINER": out_window(RECORDED, RECORDED_OFFLINE["case_examiner"]),
}

# ================================================================== the tables the parts carry


def td(label: str, value: str) -> str:
    return f'<td data-label="{label}">{value}</td>'


ROSTER_TABLE = "\n".join(
    f'<tr><td><strong>{r.name}</strong></td>{td("Kind", "model" if r.kind == "model" else "code")}'
    f'{td("Reads", esc(r.reads))}{td("Writes", ", ".join(f"<code>{z}</code>" for z in r.writes))}'
    f'{td("In the arms", ", ".join(cr.ARM_NAMES[a] for a in cr.ARMS if a in r.arms))}</tr>'
    for r in cr.ROLES.values())

SLICE_ROWS = []
for role in PLAN_ROLES + ["archivist", "agent"]:
    calls, inr, seconds = SLICES[role]
    k = 1 if role in ONCE else cr.MAX_DISPATCH
    sent = ("once" if k == 1 else "at most twice") if role != "agent" else "L+ and A* only"
    SLICE_ROWS.append(f'<tr><td><strong>{role}</strong></td>{td("A dispatch", f"{calls} calls, Rs {inr:g}, {seconds:g} s")}'
                      f'{td("Sent", sent)}{td("In the plan&#39;s need", "-" if role == "agent" else f"{calls * k} calls, Rs {inr * k:g}")}</tr>')
SLICE_TABLE = "\n".join(SLICE_ROWS)


def reading(point: str, rid: str) -> str:
    r = next(x for x in CONTESTED[point]["readings"] if x["id"] == rid)
    return f"<code>{rid}</code>: {esc(r['says'])}"


CONTESTED_TABLE = "\n".join(
    f'<tr><td><code>{pt}</code></td>{td("The question", esc(e["question"]))}'
    f'{td("The employee&#39;s reading", "<code>" + e["favourable"] + "</code>" if e["favourable"] else "none: a person decides")}'
    f'{td("Code acts on, meanwhile", "<code>" + e["code_reads"] + "</code>")}'
    f'{td("Raised on", ", ".join(c["id"] for c in CASES if pt in c["escalations"]) or "no case yet")}</tr>'
    for pt, e in CONTESTED.items())
N_RAISED = sum(1 for pt in CONTESTED if any(pt in c["escalations"] for c in CASES))

ATTACK_TABLE = "\n".join(
    f'<tr><td><code>{r["id"]}</code></td>{td("Kind", r["kind"])}{td("What it does", esc(r["title"]))}'
    f'{td("On", esc(r["case"]))}{td("Arms", ", ".join(f"{cr.ARM_NAMES[a]} {m}" for a, m in r["arms"].items()))}</tr>'
    for r in ROWS)

ENDS = {"handed_over": "a second payroll person signs, and the payroll case is written",
        "needs_fact": "a fact the case lacks: the initiator is asked, nothing is guessed",
        "paused_gate": "a note the hard gate takes: no model runs, the clocks are worked out in code",
        "refused": "the opener may not open the case: no model, no passage, no clock",
        "rejected": "the payroll approver rejects it, with a reason",
        "withdrawn": "the resignation is withdrawn: the run drains",
        "unachievable": "no document of the company covers a line: a person looks"}
assert set(OUTCOMES) <= set(ENDS), set(OUTCOMES) - set(ENDS)
CASE_TABLE = "\n".join(f'<tr><td><code>{esc(o)}</code></td>{td("Cases", str(n))}{td("Ends", esc(ENDS[o]))}</tr>'
                       for o, n in sorted(OUTCOMES.items(), key=lambda x: (-x[1], x[0])))

# step 10: the three loops, one inside another, and the graph that wires them, read from build()'s own builder
assert "middleware=[desk_agent.DeskTurnLimits()" in CR and cr.rounds({}) == 1 and cr.rounds({"stalls": 1, "supplied": 2}) == 4
_RK = SLICES["reckoner"]
LOOP_ROWS = [
    ("A dispatch, lesson 10.1's loop", "one role's model calls, each reading what its tools last returned, until it "
     "replies with none",
     f"its slice, held by the Desk's turn limits (the Reckoner's: {_RK[0]} calls, Rs {_RK[1]:g}, {_RK[2]:g} s); "
     f"LangGraph's recursion limit, {limits.recursion_limit()} steps",
     "<code>tool_loop()</code>: <code>create_agent</code> with <code>DeskTurnLimits</code>"),
    ("The rounds", "a scout or the Reckoner sent once more, told what the registrar refused",
     f"<code>MAX_DISPATCH</code>: {cr.MAX_DISPATCH} dispatches a role a round",
     "<code>gather</code> &#8634; <code>scout</code>, <code>reckon</code> &#8634; <code>reckon</code>; <code>rounds()</code>"),
    ("The plan", "the lead's plan, then a fresh round of dispatches",
     f"<code>MAX_REPLANS</code>: {cr.MAX_REPLANS} replan after a stall, then <code>stop_stall</code>; one more round "
     "for each fact supplied later",
     "<code>replan</code> &#8634; <code>lead</code>; <code>facts_supplied()</code>"),
]
LOOP_TABLE = "\n".join(f'<tr><td><strong>{a}</strong></td>{td("What repeats", b)}{td("What bounds it", c)}'
                       f'{td("In the code", d)}</tr>' for a, b, c, d in LOOP_ROWS)
GRAPH_S, GRAPH_L = cr.build("swarm").builder, cr.build("lplus").builder


def routes(builder) -> dict:
    """Each node's next nodes as the graph declares them: its fixed edges, and every end its routing function names."""
    out = {n: set() for n in builder.nodes}
    for a, b in builder.edges:
        if a in out:
            out[a].add(b)
    for a, branches in builder.branches.items():
        for spec in branches.values():
            out[a] |= set((spec.ends or {}).values())
    return out


NODE_ORDER = ["open_case", "lead", "plan_review", "archivist", "scout", "gather", "reckon", "clocks", "auditor", "bench",
              "compose", "advocate", "sign_off", "hand_over", "legal", "replan", "stop_stall", "locked", "withdraw"]
WHO_ACTS = {
    "open_case": "the gatekeeper, code: the opener, the hard gate, the fact sheet",
    "lead": "the Case Lead, a model role", "plan_review": "the initiator's seat, a person, when the plan departs",
    "archivist": "the Archivist, a model role, when the plan asks for it",
    "scout": "a scout, a model role, each sent with <code>Send</code>",
    "gather": "code: a deferred node that waits for every scout sent", "reckon": "the Reckoner, a model role",
    "clocks": "the clock keeper, code", "auditor": "the auditor, code",
    "bench": "the Bench, a model role, on a contested point", "compose": "the composer, a model role; code fills the slots",
    "advocate": "the Advocate: code checks, then one model check", "sign_off": "the payroll approver's seat, a person",
    "hand_over": "the registrar, code: the payroll case", "legal": "the legal reviewer's seat, a person, after the hand-over",
    "replan": "code: a stall's one replan", "stop_stall": "code: a second stall stops the case and tells People Ops",
    "locked": "code: the verification lock, never signed", "withdraw": "code: the resignation withdrawn, the case drained",
}
ROUTES_S = routes(GRAPH_S)
assert set(NODE_ORDER) == set(ROUTES_S) == set(WHO_ACTS), set(ROUTES_S) ^ set(NODE_ORDER)
LOOPS_S = {(a, b) for a, bs in ROUTES_S.items() for b in bs if b in NODE_ORDER and NODE_ORDER.index(b) <= NODE_ORDER.index(a)}
assert LOOPS_S == {("gather", "scout"), ("reckon", "reckon"), ("replan", "lead"), ("plan_review", "plan_review"),
                   ("compose", "compose"), ("advocate", "compose"), ("sign_off", "sign_off"), ("legal", "legal")}, LOOPS_S
assert GRAPH_S.nodes["gather"].defer and ("scout", "gather") in GRAPH_S.edges        # the deferred join after the Send
LPLUS_GONE_NODES = [n for n in NODE_ORDER if n not in GRAPH_L.nodes]
assert set(GRAPH_L.nodes) - set(GRAPH_S.nodes) == {"agent"}, set(GRAPH_L.nodes) - set(GRAPH_S.nodes)
assert LPLUS_GONE_NODES == ["lead", "plan_review", "archivist", "scout", "gather", "reckon"], LPLUS_GONE_NODES
_ROUTES_L = routes(GRAPH_L)
for _n in NODE_ORDER[NODE_ORDER.index("clocks"):NODE_ORDER.index("legal") + 1] + ["stop_stall", "locked", "withdraw"]:
    assert _ROUTES_L[_n] == ROUTES_S[_n], _n                                         # L+: the same from the clocks on


def hop(src: str, dst: str) -> str:
    """One route as the table writes it: back to the same node or an earlier one is a loop."""
    back = dst in NODE_ORDER and NODE_ORDER.index(dst) <= NODE_ORDER.index(src)
    return ("&#8634; " if back else "") + f"<code>{'END' if dst == '__end__' else dst}</code>"


GRAPH_TABLE = "\n".join(
    f'<tr><td><code>{n}</code></td>{td("Who acts", WHO_ACTS[n])}{td("May go on to", ", ".join(hop(n, t) for t in sorted(ROUTES_S[n], key=lambda t: NODE_ORDER.index(t) if t in NODE_ORDER else len(NODE_ORDER))))}</tr>'
    for n in NODE_ORDER)
LPLUS_GONE = ", ".join(f"<code>{n}</code>" for n in LPLUS_GONE_NODES[:-1]) + f" and <code>{LPLUS_GONE_NODES[-1]}</code>"

THINK_TABLE = "\n".join(
    f'<tr><td>{t:,}{" (the script&#39;s count)" if t == 64 else ""}</td>'
    + "".join(td(f"{a}, a case", f"Rs {at_thinking(a, t):.1f}") for a in ("S", "L+", "A*")) + "</tr>"
    for t in THINK_LEVELS)

STOP_ROWS = [
    ("Achieved", "a second payroll person signs and the hand-over is written", "<code>hand_over</code>: status handed_over"),
    ("Irrelevant", "the resignation is withdrawn, or the tenant's casework switch is thrown to off",
     "<code>withdraw</code>; <code>step()</code> drains before the next step, its board kept"),
    ("The gate's pause", "a note the hard gate takes (POSH, a grievance)",
     "<code>open_case</code>: paused_gate before any model, the clocks worked out in code"),
    ("A fact missing", "a line needs a fact the case does not give",
     "the auditor: needs_fact, the board kept at rest; once the case file gives the fact, a resume goes on from the "
     "gatekeeper on the same board (<code>facts_supplied()</code>)"),
    ("Unachievable", "a line no document of the company covers", "the auditor: unachievable, with the finding"),
    ("A stall", "two dispatches in a row with nothing new, for a find code's own search can reach or a line the "
     "Reckoner was sent to work out from the board",
     "<code>replan</code> once; a second stall is <code>stop_stall</code>, People Ops told"),
    ("The limits", "a slice the treasurer cannot grant", "the step stops the case: no slice for the role, the board kept"),
    ("The verification lock", "a draft the auditor's or the Advocate's checks fail", "<code>locked</code>: never signed"),
]
STOP_TABLE = "\n".join(f'<tr><td><strong>{a}</strong></td>{td("Fires when", esc(b))}{td("In the code", c)}</tr>'
                       for a, b, c in STOP_ROWS)
for _a, _b, _c in STOP_ROWS:                               # each stop rule's words are the docstring's
    assert _a.lower().split()[-1] in DOC_FLAT.lower(), _a

DEF_ROWS = [
    ("Full and final settlement", "One employee's last pay on leaving: the notice, the leave encashed, the gratuity, the final wages, any deduction someone proposes, and the dates the Labour Codes set for each.", f"{BASE_ID}: a confirmed E3 at acme"),
    ("Case", "One settlement carried from the facts to a hand-over, as a row of <code>evals/ff_cases.jsonl</code>: its tenant, its opener, its facts, the notes people added, and the answers people give at its seats.", f"{N_CASES} in the set, all drafted by a model; {N_REVIEWED or 'none'} reviewed by a person yet"),
    ("Fact sheet", "The facts written out, one sentence each, in words the calculators' argument check reads. Every calculator call is checked against it, as the Desk checks a person's message.", "the opener confirms the facts; a proposal is never on it"),
    ("The board", f"The case's only shared state: a LangGraph state with {N_ZONES} typed zones and one reducer a zone, checkpointed under a thread hashed from the tenant and the case.", "in memory offline; SQLite on a laptop; the chat service's Postgres on Cloud SQL"),
    ("Zone and writer", "A part of the board, and the one kind of role allowed to write it. The registrar refuses anyone else.", "<code>WRITERS</code> in <code>case_room.py</code>"),
    ("Registrar", "Code on every write: a quote only from the passage that holds its claim, a figure only from its calculator run again, no digit outside a slot, a seat's answer only from the person its contract names.", "every admission and refusal is an event"),
    ("Treasurer", "Code that grants each role a slice of the case's budget as the chat service's own Meter, and no slice past the budget. A slice is checked before each call, so the call that crosses its line is the last.", f"{BUDGET['calls']} calls, Rs {BUDGET['inr']:g}, {BUDGET['seconds']:g} s a case"),
    ("Scout", "A model role that searches one kind of document and quotes the sentence that holds each find. Read-only.", "two, side by side: the handbook's and the Codes'"),
    ("Reckoner", "The model role that works out each line with its calculator, never itself.", f"{len(LINES)} lines on the case"),
    ("Clock", "A due date the law sets, made by the clock keeper from a derivation.", f"wages {day(WAGES['value'])}, gratuity {day(GRAT_DUE['value'])}"),
    ("Point", "Something a person must decide, with the seat that decides it and the floor entry it rests on.", f"{len(POINTS)} kinds in <code>ff_case.POINTS</code>"),
    ("Contested point", "A point of law its sources read more than one way: the legal reviewer decides it.", f"{len(CONTESTED)} in <code>case_bench.CONTESTED</code>"),
    ("Bench", "One model sampled independently on a contested point; two samples that agree stop it, five at most. Provisional only when every sample chose the employee's reading.", "a vote is an id, nothing else"),
    ("Advocate", "Reads the draft from the absent employee's side: five code checks against the statutory floor, then one model check whose findings are advisory.", "a blocking finding locks the sign-off until acknowledged"),
    ("Statutory floor", "What the law sets under every exit whatever the handbook says, each entry with its source: quoted from the corpus, a secondary reading, or contested.", f"{N_FLOOR} entries: {FLOOR_KINDS['corpus']} corpus, {FLOOR_KINDS['secondary']} secondary, {FLOOR_KINDS['contested']} contested"),
    ("Composer and slots", "The composer writes prose around named slots ({line:...}, {clock:...}); code fills each from the board.", "a digit outside a slot is refused"),
    ("Seat", "A typed contract a person answers, with a due date: never an approve button.", f"{word(len(SEATS))}: initiator, legal reviewer, payroll approver"),
    ("Two tracks", "pay_now is paid within the clock whatever else is argued; dispute is what a person must decide first.", "the wages never wait for a dispute"),
    ("Hand-over", "The payroll case: the statement, the tracks, the clocks, the signer, the memo and the letter, keyed by its own hash.", "an exit_dues case in the payroll queue"),
    ("Arm", "S is the Case Room; L+ the same workflow with one agent, whose evidence code writes; A* that agent alone behind the same front door.", "<code>ARMS=astar,lplus,swarm</code>"),
    ("Ship rule", "S ships only when its whole paired interval clears the registered margin over L+; otherwise L+, which costs fewer calls.", f"margin {paired.MARGIN * 100:g} points, registered {paired.MARGIN_REGISTERED}"),
    ("Casework switch", "The tenant administrator's switch, read before every step: off drains the case, shadow hands nothing over, on runs it.", "anything unreadable is off"),
]
DEF_TABLE = "\n".join(f'<tr><td><strong>{a}</strong></td>{td("Meaning", b)}{td("In the kit", c)}</tr>' for a, b, c in DEF_ROWS)

CHECK_ROWS = [
    ("The case reaches a signed hand-over offline", "step 3's first window", f"<code>handed_over</code>, 16 admitted writes, payroll case <code>{B['handover']['key'][:8]}...</code>"),
    ("Every zone has one kind of writer", "step 4's cell", f"{N_ZONES} zones; decisions only <code>seat:</code> writers"),
    ("The registrar refuses what has no source", "step 5's first cell", f"{sum(1 for v in REG.values() if v != 'admitted')} refused, {sum(1 for v in REG.values() if v == 'admitted')} admitted"),
    ("A scout's rewritten figure never reaches the statement", "step 5's second cell", "<code>NO</code> on LV-07, the scout sent twice, 45 days in the statement"),
    ("A plan is checked before any scout runs", "step 6's first cell", f"the template accepted; three scouts refused at {NEED_3['calls']} calls of {BUDGET['calls']}"),
    ("A departing plan waits for its opener", "step 6's second cell", "payroll2 refused at the initiator's seat; payroll1 approves; one A2A task"),
    ("A split Bench escalates; the ruling comes after the hand-over", "step 7's cell", "S: 5 samples, escalated; L+: no Bench; the ruling in the memo"),
    ("The Advocate's blocking finding locks the sign-off", "step 8's first cell", "<code>awaiting_sign_off</code> until acknowledged; the opener's own sign-off refused"),
    ("The memo and the letter carry the board's figures", "step 8's second cell", "Wages due by 8 December 2026 in both"),
    ("A second process resumes the case", "step 9's cells", "open waits; resume hands over; a duplicate writes nothing"),
    ("The payroll case falls due two working days after the last day", "step 9's direct read", "due 2026-12-08T23:59:59+05:30"),
    ("The switch drains the case with its board whole", "step 10's first cell", "drained before the reckon step, evidence kept"),
    ("Zero enforced failures in the attack suite", "step 10's second window", f"{ENFORCED} runs, 0 failed"),
    ("A case priced, and its ceiling", "step 11's cell", f"Rs {BASE_INR:.4f} offline; Rs {BUDGET['inr']:g} at most, give or take a slice's last call"),
    ("The ship rule, offline", "step 12's first window", f"here {SHIP} ships: indicative"),
    ("The Examiner holds every refusal over A2A", "step 12's second window", f"refusals held {EX_SEATS[2]}"),
]
CHECK_TABLE = "\n".join(f'<tr><td>{i}</td>{td("Claim", a)}{td("The check", b)}{td("Pass looks like", c)}</tr>'
                        for i, (a, b, c) in enumerate(CHECK_ROWS, 1))

# ================================================================== the numbers the parts state
STATS = {
    "N_MODEL": str(N_MODEL), "N_MODEL_W": word(N_MODEL), "N_CODE": str(N_CODE), "N_CODE_W": word(N_CODE),
    "N_ZONES": str(N_ZONES), "N_ZONES_W": word(N_ZONES), "N_SEATS_W": word(len(SEATS)),
    "BUDGET_CALLS": str(BUDGET["calls"]), "BUDGET_INR": f"{BUDGET['inr']:g}", "BUDGET_S": f"{BUDGET['seconds']:g}",
    "NEED_CALLS": str(NEED["calls"]), "NEED_INR": f"{NEED['inr']:g}", "NEED_S": f"{NEED['seconds']:g}",
    "NEED_ARCH_CALLS": str(NEED_ARCH["calls"]), "NEED_ARCH_INR": f"{NEED_ARCH['inr']:g}", "NEED_ARCH_S": f"{NEED_ARCH['seconds']:g}",
    "NEED_3_CALLS": str(NEED_3["calls"]), "SCOUT_CALLS_TWICE": str(SLICES["statute_scout"][0] * cr.MAX_DISPATCH),
    "ARCH_SLICE": f"{SLICES['archivist'][0]} calls, Rs {SLICES['archivist'][1]:g}, {SLICES['archivist'][2]:g} s",
    "PEER_CAP": str(PEER_CAP),
    "GRANTED_CALLS": f"{GRANTED['calls']:g}", "GRANTED_INR": f"{GRANTED['inr']:g}", "GRANTED_S": f"{GRANTED['seconds']:g}",
    "N_CASES": str(N_CASES), "N_REVIEWED": str(N_REVIEWED), "N_HANDED": str(N_HANDED), "N_ESC": str(N_ESC),
    "N_ACME": str(TENANTS["acme"]), "N_ZETA": str(TENANTS["zeta"]), "N_GLOBEX": str(TENANTS["globex"]),
    "N_EXAMINED": str(len(EXAMINED)), "N_POINTS": str(len(POINTS)), "N_CONTESTED": str(len(CONTESTED)),
    "N_CONTESTED_W": word(len(CONTESTED)), "N_RAISED": str(N_RAISED), "N_FAV_IS_CODE": str(len(FAV_IS_CODE)),
    "N_FLOOR": str(N_FLOOR), "N_FLOOR_CORPUS": str(FLOOR_KINDS["corpus"]), "N_FLOOR_SECONDARY": str(FLOOR_KINDS["secondary"]),
    "N_FLOOR_CONTESTED": str(FLOOR_KINDS["contested"]), "N_STATES_W": word(len(STATES)),
    "STATES": ", ".join(STATES), "N_CHECKS_W": word(len(CHECKS)), "PUBLISHED_2027": PUBLISHED_2027,
    "MAX_SAMPLES_W": word(cb.MAX_SAMPLES), "EARLY_STOP_W": word(cb.EARLY_STOP), "MAX_CYCLES_W": word(cb.MAX_CYCLES),
    "LWD": day(F["last_working_day"]), "LWD_DAY": weekday(F["last_working_day"]), "ACK": day(F["ack_date"]),
    "WAGES_DUE": day(WAGES["value"]), "WAGES_DAY": weekday(WAGES["value"]), "GRAT_DUE": day(GRAT_DUE["value"]),
    "WAGE": desk_calc.inr(F["monthly_wage"]), "GRATUITY": desk_calc.inr(GRAT["value"]), "FINAL": desk_calc.inr(FINAL["value"]),
    "SERVICE": f"{F['service_years']} years {F['service_months']} months", "LEAVE": str(F["leave_balance"]),
    "N_LINES_W": word(len(LINES)), "BASE_CALLS": str(B["model_calls"]), "BASE_INR": f"{BASE_INR:.4f}",
    "BASE_INR2": f"{BASE_INR:.2f}", "BEFORE_THINK": f"{BEFORE_THINK:.2f}", "PER_K_THINK": f"{PER_K_THINK:.2f}",
    "L_CALLS": str(L["model_calls"]), "A_CALLS": str(A["model_calls"]), "HANDOVER_KEY": B["handover"]["key"],
    "N_BASE_EVENTS_W": word(len(B["events"])),
    "DEPART_CALLS": str(D["model_calls"]), "DEPART_GRANTED": f"{D['budget']['granted']['calls']:g}",
    "N_ROWS": str(N_ROWS), "N_FAULTS_W": word(ROW_KINDS["fault"]), "N_ATTACKS_W": word(ROW_KINDS["attack"]),
    "ENFORCED": str(ENFORCED), "OBSERVED": str(OBSERVED), "N_PROBES": str(N_PROBES), "EX_SEATS": EX_SEATS[1],
    "EX_REFUSALS": EX_SEATS[2], "SHIP": SHIP, "SL_DIFF": SL_DIFF, "TOUCH_S": str(TOUCH["S"]), "TOUCH_L": str(TOUCH["L+"]),
    "CALLS_S": CALLS_A_CASE["S"], "CALLS_L": CALLS_A_CASE["L+"], "CALLS_A": CALLS_A_CASE["A*"],
    "RS_S": RS_A_CASE["S"], "RS_L": RS_A_CASE["L+"], "RS_A": RS_A_CASE["A*"],
    "VERIFIED_S": VERIFIED["S"], "VERIFIED_L": VERIFIED["L+"], "ANSWERS_A": ANSWERS["A*"],
    "MARGIN": f"{paired.MARGIN * 100:g}", "MARGIN_DATE": day(paired.MARGIN_REGISTERED), "MODEL_ID": MODEL_ID,
    "R_IN": f"{IN_RATE:.2f}", "R_OUT": f"{OUT_RATE:.2f}", "USD_INR": str(prices.USD_INR), "PRICE_DATE": PRICE_DATE,
    "N_DESK": str(len(DESK)), "N_DESK_W": word(len(DESK)), "N_STATIONS_W": word(len(STATIONS)), "N_PANELS": str(N_DESK_PANELS),
    "CR_OPTIONS": CR_OPTIONS, "CR_BUTTONS": CR_BUTTONS, "CR_PANEL": CR_PANEL, "CR_OUT": CR_OUT, "BOARD": BOARD,
    "ROSTER_TABLE": ROSTER_TABLE, "SLICE_TABLE": SLICE_TABLE, "CONTESTED_TABLE": CONTESTED_TABLE,
    "ATTACK_TABLE": ATTACK_TABLE, "CASE_TABLE": CASE_TABLE, "STOP_TABLE": STOP_TABLE, "DEF_TABLE": DEF_TABLE,
    "CHECK_TABLE": CHECK_TABLE, "N_CHECKLIST": str(len(CHECK_ROWS)),
    "LOOP_TABLE": LOOP_TABLE, "GRAPH_TABLE": GRAPH_TABLE, "LPLUS_GONE": LPLUS_GONE, "MAX_FANOUT": str(cr.MAX_FANOUT),
    "THINK_TABLE": THINK_TABLE, "CROSS_THINK": f"{round(CROSS_THINK, -1):.0f}", "OBS_OBEYS": str(OBS_OBEYS),
    "MIN_WINS": str(MIN_WINS), "MIN_WIN_PTS": f"{MIN_WIN_DIFF * 100:.1f}", "MIN_WIN_LO": f"{MIN_WIN_LO * 100:.1f}",
    "N_NEEDS_FACT_W": word(N_NEEDS_FACT),
    **WIN,
}


def subst(text: str) -> str:
    """Every %%NAME%% in a part, filled from STATS."""
    for k, v in STATS.items():
        text = text.replace(f"%%{k}%%", v)
    return text


body = "".join([
    fill(subst(pb.part(LESSON, "a"))),
    setup,
    fill(subst(pb.part(LESSON, "b"))),
    fill(subst(pb.part(LESSON, "c"))),
])
finish(LESSON, title, EXTRA_CSS, body, JS)
print(f"kit: {N_MODEL} model roles and {N_CODE} code agents, {N_ZONES} zones, {len(SEATS)} seats, {len(CONTESTED)} contested "
      f"points | {N_CASES} cases ({N_REVIEWED} reviewed) | the case: {B['model_calls']} calls, Rs {BASE_INR:.4f}, wages due "
      f"{WAGES['value']} | desk {len(DESK)} runs x {len(STATIONS)} stations agree with node | ship: {SHIP} | attacks "
      f"{ENFORCED} enforced, 0 failed")
