"""Lesson 1.6: Verify it yourself: the checklist

Each swap on this page reached past the kit's own rows. Revision 3's text went into acme's RAG Engine corpus and Vertex AI Search data store while version 1 left them, and the undo copied version 1's text back from its own rows while revision 3 left. A copy that fails is one log line, mirror_failed, never a failed ingest (services/ingest/managed.py), and nothing puts it back on its own: on the author's lane a handbook undo like step 7's met one 429 from RAG Engine's own embedding calls and left acme's corpus with no handbook at all while acme was pinned to it. The pin back in the setup section sends acme's questions to that corpus again, so hold both stores against the ledger before you run it. The check only reads. Read drift with care. The check holds each store against every version the ledger calls current, and the mirror copies text only, so the corpus's 3 pictures are missing from both stores for good (lesson 7.3 shows why). The stores are whole when missing is 3, the keys it lists are the pictures' above, and orphans is 0. A larger missing is a text version a store lacks, the handbook after a failed undo among them: the block below uploads every such version through the worker's own mirror, counts the pictures it leaves, and reads the stores again. A Vertex AI Search import takes minutes, so a version missing from vertex_search alone just after a change may still be on its way: read the stores again a few minutes later before you sync. orphans above 0 is the other kind of drift, a version a store still holds after the ledger stopped calling it current, such as revision 3 with its 90 days; make managed-sync removes nothing, so leave acme on the kit's own index until lesson 7.3. Then put the pin back with the setup section's last block.

Run order inside this file:
1. Before the pin back: acme's managed stores against the ledger (source window 29)

Prerequisites: workshop setup; see this lesson README.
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
COMMANDS_01 = """make -s managed-sync PROJECT=$PROJECT TENANT_ONLY=acme
make -s managed-status PROJECT=$PROJECT TENANT_ONLY=acme

"""

def step_01_before_the_pin_back_acme_s_managed_stores(session):
    """Run Before the pin back: acme's managed stores against the ledger at this checkpoint.

    Each swap on this page reached past the kit's own rows. Revision 3's text went into acme's RAG Engine corpus and Vertex AI Search data store while version 1 left them, and the undo copied version 1's text back from its own rows while revision 3 left. A copy that fails is one log line, mirror_failed, never a failed ingest (services/ingest/managed.py), and nothing puts it back on its own: on the author's lane a handbook undo like step 7's met one 429 from RAG Engine's own embedding calls and left acme's corpus with no handbook at all while acme was pinned to it. The pin back in the setup section sends acme's questions to that corpus again, so hold both stores against the ledger before you run it. The check only reads. Read drift with care. The check holds each store against every version the ledger calls current, and the mirror copies text only, so the corpus's 3 pictures are missing from both stores for good (lesson 7.3 shows why). The stores are whole when missing is 3, the keys it lists are the pictures' above, and orphans is 0. A larger missing is a text version a store lacks, the handbook after a failed undo among them: the block below uploads every such version through the worker's own mirror, counts the pictures it leaves, and reads the stores again. A Vertex AI Search import takes minutes, so a version missing from vertex_search alone just after a change may still be on its way: read the stores again a few minutes later before you sync. orphans above 0 is the other kind of drift, a version a store still holds after the ledger stopped calling it current, such as revision 3 with its 90 days; make managed-sync removes nothing, so leave acme on the kit's own index until lesson 7.3. Then put the pin back with the setup section's last block.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — only if a store is missing more than the pictures (uploads what it lacks, then the check again).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: {"event": "mirror_ok", "store": "rag_engine", "tenant": "acme", "doc_key": "acme_...", "op": "upsert", "result": "projects/NUMBER/locations/us-central1/ragCorpora/.../ragFiles/..."}
    {"tenant": "acme", "store": "rag_engine", "missing": 4, "uploaded": 1, "failed_or_not_permitted": [], "pictures": 3}
    {"tenant": "acme", "store": "vertex_search", "missing": 3, "uploaded": 0, "failed_or_not_permitted": [], "pictures": 3}
    {"tenant": "acme", "store": "rag_engine", "ledger_current": 22, "held": 19, "missing": 3, "orphans": 0, "status": "drift", "missing_doc_keys": ["acme_0994e77d2016...", "acme_80403acbbf9b...", "acme_ef63c85dc631..."], "orphan_doc_keys": []}
    {"tenant": "acme", "store": "vertex_searc
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_29', step_01_before_the_pin_back_acme_s_managed_stores),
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
