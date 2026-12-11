"""Lesson 1.6: Verify it yourself: the checklist

Each swap on this page reached past the kit's own rows. Revision 3's text went into acme's RAG Engine corpus and Vertex AI Search data store while version 1 left them, and the undo copied version 1's text back from its own rows while revision 3 left. A copy that fails is one log line, mirror_failed, never a failed ingest (services/ingest/managed.py), and nothing puts it back on its own: on the author's lane a handbook undo like step 7's met one 429 from RAG Engine's own embedding calls and left acme's corpus with no handbook at all while acme was pinned to it. The pin back in the setup section sends acme's questions to that corpus again, so hold both stores against the ledger before you run it. The check only reads.

Run order inside this file:
1. Before the pin back: acme's managed stores against the ledger (source window 27)

Prerequisites: demo_07_the_gate_goes_red_and_the_two_ways_back_to_green.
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


# Original CLI workflow for step_01_before_the_pin_back_acme_s_managed_stores.
COMMANDS_01 = """make -s managed-status PROJECT=$PROJECT TENANT_ONLY=acme   # -s: the stores' lines, without make's echo of the command

"""

def step_01_before_the_pin_back_acme_s_managed_stores(session):
    """Run Before the pin back: acme's managed stores against the ledger at this checkpoint.

    Each swap on this page reached past the kit's own rows. Revision 3's text went into acme's RAG Engine corpus and Vertex AI Search data store while version 1 left them, and the undo copied version 1's text back from its own rows while revision 3 left. A copy that fails is one log line, mirror_failed, never a failed ingest (services/ingest/managed.py), and nothing puts it back on its own: on the author's lane a handbook undo like step 7's met one 429 from RAG Engine's own embedding calls and left acme's corpus with no handbook at all while acme was pinned to it. The pin back in the setup section sends acme's questions to that corpus again, so hold both stores against the ledger before you run it. The check only reads.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT, before the pin back (read-only).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: {"tenant": "acme", "store": "rag_engine", "ledger_current": 22, "held": 19, "missing": 3, "orphans": 0, "status": "drift", "missing_doc_keys": ["acme_0994e77d2016...", "acme_80403acbbf9b...", "acme_ef63c85dc631..."], "orphan_doc_keys": []}
    {"tenant": "acme", "store": "vertex_search", "ledger_current": 22, "held": 19, "missing": 3, "orphans": 0, "status": "drift", "missing_doc_keys": ["acme_0994e77d2016...", "acme_80403acbbf9b...", "acme_ef63c85dc631..."], "orphan_doc_keys": []}
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_27', step_01_before_the_pin_back_acme_s_managed_stores),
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
