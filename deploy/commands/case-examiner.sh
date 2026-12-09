#!/usr/bin/env bash
# make case-examiner (mk/casework.mk): the Examiner (commands/case_examiner.py, workshop lesson 10.15; the Case Room,
# Phase 3), the case suite against the Case Room's A2A face, its seats played from the cases' fixtures and a replay
# bundle written that evals/case_eval.py --replay regrades at Rs 0. With -m as its first argument it runs that module
# instead, in the same venv: make case-tests runs commands/tests/test_case_a2a.py so.
# It runs in ~/case-a2a-venv, made here if it is missing, with the chat image's pins and the A2A peer's
# (services/agent/requirements.txt), which resolve together: the face is an A2A server (a2a-sdk's http-server extra),
# and the Archivist's tests run the kit's own peer (google-adk's MCP toolset). The chat image's own pins leave both out.
# The same without make:  bash commands/case-examiner.sh --offline        (from deploy/)
set -euo pipefail
VENV="${CASE_A2A_VENV:-$HOME/case-a2a-venv}"
[ -x "$VENV/bin/python" ] || "${PY:-python3}" -m venv "$VENV"
"$VENV/bin/pip" install -q -r services/chat/requirements.txt -r services/agent/requirements.txt
if [ "${1:-}" = "-m" ]; then
  exec "$VENV/bin/python" "$@"
fi
exec "$VENV/bin/python" commands/case_examiner.py "$@"
