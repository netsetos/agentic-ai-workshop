"""Lesson 10.12: The roster and the board: who may write each zone

The cell imports case_room.py, which needs only the standard library at import, and prints each zone with its writers, the roster's counts and the caps, and the case's budget.

Run order inside this file:
1. Do it: the zones and their writers, from the kit (source window 17)

Prerequisites: demo_03_on_your_lane_the_case_offline_at_rs_0_then_on_gemini.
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


def step_01_the_zones_and_their_writers_from_the_kit(session):
    """Run Do it: the zones and their writers, from the kit at this checkpoint.

    The cell imports case_room.py, which needs only the standard library at import, and prints each zone with its writers, the roster's counts and the caps, and the case's budget.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (a Python cell, the standard library; Rs 0: no model, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: facts            gatekeeper
    notes            gatekeeper
    plan             case_lead
    evidence         agent, handbook_scout, statute_scout
    derivations      agent, reckoner
    clocks           clock_keeper
    statuses         auditor
    points           auditor
    findings         auditor
    draft            code, composer
    interpretations  bench, seat:legal_reviewer
    advocacy         advocate
    inventory        archivist
    decisions        seat:initiator, seat:legal_reviewer, seat:payroll_approver
    events           registrar
    budget           treasurer
    the swarm: 8 model roles, 5 code agents; at most 4 scouts at once, each sent at most 2 times a round; 1 replan
    a case's budget: 80 calls, 40 inr, 900 seconds
    """
    import sys, warnings
    warnings.filterwarnings("ignore", category=UserWarning)
    sys.path[:0] = ["commands", "."]
    import case_room as cr                                     # the standard library and shared/ only, at import
    for zone in cr.ZONES:                                      # each zone, and the one kind of writer the registrar lets in
        print(f"{zone:16} {', '.join(sorted(cr.WRITERS[zone]))}")
    swarm = [r for r in cr.ROLES.values() if "swarm" in r.arms]
    print(f"the swarm: {sum(r.kind == 'model' for r in swarm)} model roles, {sum(r.kind == 'code' for r in swarm)} code "
          f"agents; at most {cr.MAX_FANOUT} scouts at once, each sent at most {cr.MAX_DISPATCH} times a round; {cr.MAX_REPLANS} replan")
    print("a case's budget:", ", ".join(f"{v:g} {k}" for k, v in cr.BUDGET.items()))

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_17', step_01_the_zones_and_their_writers_from_the_kit),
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
