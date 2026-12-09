"""Lesson 10.12: Cost: the treasurer, the slices, and the case priced

The cell runs this page's case on S and sums every model call it made by role, with the script's own counts: four characters a token for what each call is sent and writes, and 64 thinking tokens a call. It prices them at the kit's rates, shared/prices.py, and splits off the thinking, which a live model decides for itself.

Run order inside this file:
1. Do it: the case priced, call by call (source window 72)

Prerequisites: demo_10_failure_modes_the_stop_rules_the_switch_the_faults_and_the_attacks.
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


# Original CLI workflow for step_01_the_case_priced_call_by_call.
COMMANDS_01 = """~/graph-venv/bin/python - <<'PY'
import copy, json, logging, sys, warnings
warnings.filterwarnings("ignore", category=UserWarning)
logging.disable(logging.CRITICAL)                          # the kit's own log lines, off for a printout
sys.path[:0] = ["commands", "services/chat", "."]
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
      f"{b['budget']['calls']:g}, Rs {b['budget']['inr']:g}, {b['budget']['seconds']:g} s; spent {b['calls']} calls, Rs {b['inr']:.4f}")
PY

"""

def step_01_the_case_priced_call_by_call(session):
    """Run Do it: the case priced, call by call at this checkpoint.

    The cell runs this page's case on S and sums every model call it made by role, with the script's own counts: four characters a token for what each call is sent and writes, and 64 thinking tokens a call. It prices them at the kit's rates, shared/prices.py, and splits off the thinking, which a live model decides for itself.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (a Python cell in ~/graph-venv; Rs 0: the scripted model and the kit's corpus, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: role            calls     in thinking visible       Rs
    case_lead           1    296       64      94   0.1385
    handbook_scout      3   1285      192     100   0.3500
    statute_scout       3   7144      192     189   1.1537
    reckoner            7   8020      448     108   1.3770
    composer            1    111       64      52   0.0881
    advocate            1   1522       64       4   0.2374
    the case           16 Rs 3.3447 at gemini-3.6-flash's $1.50 in and $7.50 out per million, Rs 85 to the dollar
    before thinking Rs 2.6919; each 1,000 thinking tokens a call adds Rs 10.2000
    the treasurer granted 37 calls, Rs 18.5, 410 s of the case's 80, Rs 40, 900 s; spent 16 calls, Rs 3.3447
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_72', step_01_the_case_priced_call_by_call),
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
