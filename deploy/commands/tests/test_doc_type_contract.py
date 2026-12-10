"""The chat tools' doc_type contract (the uplift plan's B15, 10 December 2026): services/chat/tools.py.

    python -m unittest commands/tests/test_doc_type_contract.py -v      # from deploy/

retrieve's doc_type is all or a class of shared/doc_types.CLASSES, never a free string, and a class no document of the
tenant is registered as is refused before rag-api is asked, naming the classes the tenant's documents are registered
as and the way on (doc_type all). Before, the filter went to rag-api, which emptied the pool and answered like a corpus
that holds nothing: a lane's acme corpus carries no class, and smoke-chat's LangGraph turn filtered itself empty.

This file needs only the standard library and runs in CI's shared interpreter: it reads tools.py's source. What needs
the chat image's pins runs in commands/tests/test_chat_brains.py, which CI's chat-pins step already runs: the enum as
LangChain and ADK declare it, the registry check (an unheld class refused with the tenant's classes named, all, the
local profile and an unreadable registry refusing nothing, the minute's cache) and the refusal as an error result in
all three brains. No test calls a model, Firestore or rag-api.
"""
from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
if str(KIT) not in sys.path:
    sys.path.insert(0, str(KIT))
from shared import doc_types  # noqa: E402 - the standard library only

TOOLS_SRC = (KIT / "services/chat/tools.py").read_text(encoding="utf-8")
CONTRACT = ["all", *doc_types.CLASSES]


class TheContractInTheSource(unittest.TestCase):
    def test_doc_type_is_all_or_a_registered_class(self):
        tree = ast.parse(TOOLS_SRC)
        [alias] = [n.value for n in tree.body if isinstance(n, ast.Assign)
                   and [getattr(t, "id", None) for t in n.targets] == ["DocType"]]
        self.assertEqual(ast.unparse(alias.value), "Literal")
        self.assertEqual([e.value for e in alias.slice.elts], CONTRACT)
        for fn in ("def retrieve(query: str, doc_type: DocType = \"all\", top_k: int = 5,",
                   "    def retrieve(query: str, doc_type: DocType = \"all\", top_k: int = 5) -> dict:"):
            self.assertIn(fn, TOOLS_SRC)                           # the @tool and ADK's twin, the same contract

    def test_the_description_names_the_classes_and_no_other(self):
        line = next(l for l in TOOLS_SRC.splitlines() if l.strip().startswith("doc_type: The class of document"))
        self.assertIn("(" + ", ".join(doc_types.CLASSES) + "), or all", line)
        for gone in ("form", "research_paper"):                    # the classes no document was ever registered as
            self.assertNotIn(gone, line)


if __name__ == "__main__":
    unittest.main()
