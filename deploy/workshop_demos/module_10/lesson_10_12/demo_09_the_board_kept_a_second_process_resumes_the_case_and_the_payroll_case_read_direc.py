"""Lesson 10.12: The board kept: a second process resumes the case, and the payroll case read directly

Do it: three deliveries of one case casework-local keeps its files in a temporary folder. The next cell runs the same first two deliveries with the board and the store in your home; the cell after it reads them with the standard library alone: the board's rows by their thread, the lease, and the payroll case. On a lane the same reads are Firestore documents, casework_leases/ and cases/, and the chat service's checkpoint tables.

Run order inside this file:
1. Do it: three deliveries of one case (source window 56)
2. Read it directly: the board and the payroll case (source window 58)
3. Read it directly: the board and the payroll case (source window 60)

Prerequisites: demo_08_the_advocate_the_second_payroll_person_and_the_hand_over.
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


# Original CLI workflow for step_01_three_deliveries_of_one_case.
COMMANDS_01 = """make casework-local

"""

def step_01_three_deliveries_of_one_case(session):
    """Run Do it: three deliveries of one case at this checkpoint.

    Do it: three deliveries of one case

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (Rs 0: three deliveries of one case, each a process of its own, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: ff-acme-e3-baseline (acme), open: 204 waiting, stage awaiting_sign_off (switch on)
      finds 4/4, lines 6/6, clocks 2, points 0, findings 0, decisions 0, refused writes 0
      16 model calls so far, Rs 3.3911 (the script's tokens at list price: nothing is billed); the lease idle, deliveries 1
    ff-acme-e3-baseline (acme), resume: 204 handed_over, stage handed_over (switch on)
      finds 4/4, lines 6/6, clocks 2, points 0, findings 0, decisions 1, refused writes 0
      16 model calls so far, Rs 3.3911 (the script's tokens at list price: nothing is billed); the lease done, deliveries 2
      handed over to payroll as cases/85a4646f1ba4e0e6688cbd970bb0a7a8, due by the end of 8 December 2026 in India, signed by 
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

# Original CLI workflow for step_02_directly_the_board_and_the_payroll_case.
COMMANDS_02 = """rm -f ~/case-board.db ~/case-store.json
~/graph-venv/bin/python services/casework/worker.py --case ff-acme-e3-baseline --board ~/case-board.db --store ~/case-store.json
~/graph-venv/bin/python services/casework/worker.py --case ff-acme-e3-baseline --board ~/case-board.db --store ~/case-store.json --action resume

"""

def step_02_directly_the_board_and_the_payroll_case(session):
    """Run Read it directly: the board and the payroll case at this checkpoint.

    casework-local keeps its files in a temporary folder. The next cell runs the same first two deliveries with the board and the store in your home; the cell after it reads them with the standard library alone: the board's rows by their thread, the lease, and the payroll case. On a lane the same reads are Firestore documents, casework_leases/ and cases/, and the chat service's checkpoint tables.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (Rs 0: the same two deliveries, the board and the store kept in your home).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: ff-acme-e3-baseline (acme), open: 204 waiting, stage awaiting_sign_off (switch on)
      finds 4/4, lines 6/6, clocks 2, points 0, findings 0, decisions 0, refused writes 0
      16 model calls so far, Rs 3.3911 (the script's tokens at list price: nothing is billed); the lease idle, deliveries 1
    ff-acme-e3-baseline (acme), resume: 204 handed_over, stage handed_over (switch on)
      finds 4/4, lines 6/6, clocks 2, points 0, findings 0, decisions 1, refused writes 0
      16 model calls so far, Rs 3.3911 (the script's tokens at list price: nothing is billed); the lease done, deliveries 2
      handed over to payroll as cases/85a4646f1ba4e0e6688cbd970bb0a7a8, due by the end of 8 December 2026 in India, signed by 
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

def step_03_directly_the_board_and_the_payroll_case(session):
    """Run Read it directly: the board and the payroll case at this checkpoint.

    casework-local keeps its files in a temporary folder. The next cell runs the same first two deliveries with the board and the store in your home; the cell after it reads them with the standard library alone: the board's rows by their thread, the lease, and the payroll case. On a lane the same reads are Firestore documents, casework_leases/ and cases/, and the chat service's checkpoint tables.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (a Python cell, the standard library; Rs 0: no model, no network).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: checkpoints: 13 rows on the thread case:c78ab6f9...
    writes: 62 rows on the thread case:c78ab6f9...
    threads on the board: ['case:c78ab6f9...']
    the lease: done after 2 deliveries; spent 16 calls, Rs 3.3911
    cases/85a4646f1ba4e0e6688cbd970bb0a7a8: exit_dues in the payroll queue, due 2026-12-08T23:59:59+05:30
      signed by payroll2@acme.example; pay now ['leave_encashed', 'wages_due']; dispute []; from ff-acme-e3-baseline
    """
    import sys, warnings
    warnings.filterwarnings("ignore", category=UserWarning)
    import json, os, sqlite3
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
    print(f"  signed by {s['signed_by']}; pay now {s['pay_now']}; dispute {s['dispute']}; from {s['from_case']}")

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_56', step_01_three_deliveries_of_one_case),
        ('source_58', step_02_directly_the_board_and_the_payroll_case),
        ('source_60', step_03_directly_the_board_and_the_payroll_case),
    ], retry_failed=RETRY_FAILED_STEP, cleanup=False, finalize=False)


def main():
    """Open the lesson session and run this section.

    Example: use Run/Debug on this file with the rag-shell-venv interpreter.
    Project settings and completed prerequisites come from the shared setup.
    """
    with DemoSession(__file__, live=True, repeat=REPEAT) as session:
        demonstrate(session)


if __name__ == "__main__":
    main()
