"""Lesson 10.12: The plan, the first seat and the Archivist

The template sends one scout for each kind of document the case's lines rest on: the handbook's scout for NP-03 and LV-07, the statute scout for the gratuity's section and the wages' two working days. A lead may split a scout's finds over more scout steps, up to four awake at once, and the check takes that: the finds are still the template's. What stops it is the budget. Each scout is counted at its slice twice, since it may be sent twice, so a third scout adds 8 calls to the plan's need. The cell asks check_plan() about five plans for this page's case, no model involved. The cell patches the scripted lead as the kit's own tests do, so that its plan adds an Archivist query, and plays the initiator's seat twice: first with payroll2@acme.example, who did not open the case, then with payroll1@acme.example, who did. The Archivist's peer is a stand-in in the same process, answering from acme's corpus inventory with no A2A library, as the kit's tests give it: this run makes no A2A call. Step 12's A2A is another hop, the Examiner calling the Case Room's own face.

Run order inside this file:
1. Do it: plans the check refuses, three scouts among them (source window 33)
2. Do it: a plan that departs, and the seat it waits at (source window 35)

Prerequisites: demo_05_the_registrar_s_rules_and_a_scout_s_figure_refused.
Use the existing rag-shell-venv interpreter; Run or Debug this file.
The functions below contain the lesson examples in source order. Helpers
supply configuration, authentication, state and CLI execution. See README.md
for expected observations, effects and the next file; GUIDE.md retains prose.
Example: open this file at the matching HTML heading, Run once, then inspect
the observations below before continuing to the next numbered section.
A successful process is not proof that a live result matched the sample.

"""
from workshop_helpers.session import DemoSession
from workshop_helpers.steps import manual_checkpoint, run_steps

# REPEAT replays the whole file; use only after reviewing its effects.
REPEAT = False
# A failed function may have partial effects. Inspect its saved attempt first.
RETRY_FAILED_STEP = False


def step_01_plans_the_check_refuses_three_scouts_among(session):
    """Run Do it: plans the check refuses, three scouts among them at this checkpoint.

    The template sends one scout for each kind of document the case's lines rest on: the handbook's scout for NP-03 and LV-07, the statute scout for the gratuity's section and the wages' two working days. A lead may split a scout's finds over more scout steps, up to four awake at once, and the check takes that: the finds are still the template's. What stops it is the budget. Each scout is counted at its slice twice, since it may be sent twice, so a third scout adds 8 calls to the plan's need. The cell asks check_plan() about five plans for this page's case, no model involved.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (a Python cell, the standard library; Rs 0: no model, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: the template, as the lead adapts it: accepted
    three scouts: the statute scout's finds split: refused: its slices, with a second dispatch each, need 85 calls: the case has 80
    five scouts at once: refused: 5 scouts at once; at most 4
    a step the template does not have: refused: step 'call_employee' is not one of the template's: scout, reckon, audit, compose, sign_off, hand_over, or an added archivist or bench step
    an Archivist query before the reckoner: accepted, and departs: an Archivist query: which handbook version was in force on 2026-10-05
    """
    import sys, warnings
    warnings.filterwarnings("ignore", category=UserWarning)
    sys.path[:0] = ["commands", "."]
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
        print(f"{what}: " + (f"refused: {why}" if why else "accepted" + (f", and departs: {'; '.join(gone)}" if gone else "")))

# Original CLI workflow for step_02_a_plan_that_departs_and_the_seat_it_waits.
COMMANDS_02 = """~/graph-venv/bin/python - <<'PY'
import copy, json, logging, sys, warnings
warnings.filterwarnings("ignore", category=UserWarning)
logging.disable(logging.CRITICAL)                          # the kit's own log lines, off for a printout
sys.path[:0] = ["commands", "services/chat", "."]
import case_room as cr
import case_archivist

case = cr.case_by_id("ff-acme-e3-baseline")
opener = case["opened_by"]                                 # payroll1@acme.example opened the case
case["seats"]["plan_review"] = [{**opener, "email": "payroll2@acme.example", "decision": "approve"},
                                {**opener, "decision": "approve"}]


def departing(c, call):
    \"\"\"The scripted lead's plan with an Archivist query added before the reckoner, as the kit's tests patch it.\"\"\"
    steps = cr.template_plan(c)["steps"]
    return json.dumps({"steps": steps[:2] + [{"step": "archivist", "date": c["facts"]["ack_date"]}] + steps[2:]})


async def peer(question, metadata, wait_s):
    \"\"\"The peer's answer offline, as the kit's tests give it: acme's corpus inventory, with no A2A library.\"\"\"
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
      f"{rec['budget']['budget']['calls']:g} calls")
PY

"""

def step_02_a_plan_that_departs_and_the_seat_it_waits(session):
    """Run Do it: a plan that departs, and the seat it waits at at this checkpoint.

    The cell patches the scripted lead as the kit's own tests do, so that its plan adds an Archivist query, and plays the initiator's seat twice: first with payroll2@acme.example, who did not open the case, then with payroll1@acme.example, who did. The Archivist's peer is a stand-in in the same process, answering from acme's corpus inventory with no A2A library, as the kit's tests give it: this run makes no A2A call. Step 12's A2A is another hop, the Examiner calling the Case Room's own face.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (a Python cell in ~/graph-venv; Rs 0: the scripted model and the kit's corpus, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: departs: an Archivist query: which handbook version was in force on 2026-10-05
      ok  case_lead       -> plan      plan 1
      NO  seat:initiator  -> decisions approve by payroll2@acme.example: a departing plan is approved by the person who opened the case
      ok  seat:initiator  -> decisions approve by payroll1@acme.example
      ok  archivist       -> inventory the hand-off to documind_peer
      ok  archivist       -> inventory a2a task to documind_peer
      ok  archivist       -> inventory the peer's answer, scanned
      ok  archivist       -> inventory hr_policy_2026.md in force on 2026-10-05
    inventory: hr_policy_2026.md (indexed, 1 handbook) in force on 2026-10-05, from a2a:documind_peer
    then the scouts, 
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_33', step_01_plans_the_check_refuses_three_scouts_among),
        ('source_35', step_02_a_plan_that_departs_and_the_seat_it_waits),
    ], retry_failed=RETRY_FAILED_STEP, cleanup=False, finalize=False)


def main():
    """Open the lesson session and run this section.

    Example: use Run/Debug on this file with the rag-shell-venv interpreter.
    Project settings and completed prerequisites come from the shared setup.
    """
    with DemoSession(__file__, live=False, repeat=REPEAT) as session:
        demonstrate(session)


if __name__ == "__main__":
    main()
