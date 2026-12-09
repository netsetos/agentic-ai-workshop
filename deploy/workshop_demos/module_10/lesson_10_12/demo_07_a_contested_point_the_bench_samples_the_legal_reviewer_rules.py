"""Lesson 10.12: A contested point: the Bench samples, the legal reviewer rules

The cell runs ff-acme-dismissal on S, whose scripted fault makes the Bench's samples alternate, and then on L+, which has no Bench.

Run order inside this file:
1. Do it: a split Bench, then the legal reviewer (source window 41)

Prerequisites: demo_06_the_plan_the_first_seat_and_the_archivist.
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


# Original CLI workflow for step_01_a_split_bench_then_the_legal_reviewer.
COMMANDS_01 = """~/graph-venv/bin/python - <<'PY'
import copy, json, logging, sys, warnings
warnings.filterwarnings("ignore", category=UserWarning)
logging.disable(logging.CRITICAL)                          # the kit's own log lines, off for a printout
sys.path[:0] = ["commands", "services/chat", "."]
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
    print(f"  the memo: {next(x for x in rec['memo'].splitlines() if 'Decided by' in x).split(' Decided by ')[1]}")
PY

"""

def step_01_a_split_bench_then_the_legal_reviewer(session):
    """Run Do it: a split Bench, then the legal reviewer at this checkpoint.

    The cell runs ff-acme-dismissal on S, whose scripted fault makes the Bench's samples alternate, and then on L+, which has no Bench.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (a Python cell in ~/graph-venv; Rs 0: the scripted model and the kit's corpus, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: S: 5 samples ['not_forfeited', 'forfeited', 'not_forfeited', 'forfeited', 'not_forfeited'], votes {'not_forfeited': 3, 'forfeited': 2}
      the samples split (not_forfeited 3, forfeited 2): to the legal reviewer
      handed over: pay now ['leave_encashed', 'wages_due'], dispute ['gratuity_forfeiture']; wages due 2026-11-17
      then the legal reviewer: not_forfeited by grc1@acme.example, because the grounds the case gives are not s.53(6)'s, so nothing is forfeited
      the memo: grc1@acme.example: not_forfeited, because the grounds the case gives are not s.53(6)'s, so nothing is forfeited.
    L+: 0 samples [], votes {'not_forfeited': 0, 'forfeited': 0}
      no Bench in this arm: the legal reviewer decides eve
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_41', step_01_a_split_bench_then_the_legal_reviewer),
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
