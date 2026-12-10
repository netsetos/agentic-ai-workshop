FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends tini ca-certificates && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --shell /bin/bash --uid 10001 app
WORKDIR /app
# BUILD CONTEXT IS deploy/, as for the chat service: the worker runs commands/case_room.py's graph, whose model roles
# are the chat service's (services/chat/: the Desk agent, its tools and limits), on shared/, and serves its A2A face
# (commands/case_a2a.py). The image is laid out as deploy/ is, so case_room.py finds them where it looks
# (KIT/commands, KIT/services/chat, KIT), and every module of commands/ the graph or the face imports is copied
# (commands/tests/test_case_worker.py holds the list closed). No evals/: a live worker reads its cases from
# Firestore, and the kit's corpus is the local run's.
#     docker build -f services/casework/Dockerfile -t documind-casework .      # run from deploy/
COPY services/casework/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=app:app shared/ ./shared/
COPY --chown=app:app services/chat/ ./services/chat/
COPY --chown=app:app commands/case_room.py commands/case_board.py commands/agent_patterns.py ./commands/
COPY --chown=app:app commands/case_seats.py commands/case_bench.py commands/case_tools.py ./commands/
COPY --chown=app:app commands/case_archivist.py commands/case_a2a.py ./commands/
# The tenant's handbook files: case_room.handbook_stems() reads evals/manifest.json when the registrar checks a handbook
# clause's provenance. Without it, the first live case that admitted a clause failed with FileNotFoundError (9 Dec 2026).
COPY --chown=app:app evals/manifest.json ./evals/manifest.json
COPY --chown=app:app services/casework/ ./services/casework/
USER app
WORKDIR /app/services/casework
ENV PORT=8080 PYTHONUNBUFFERED=1
EXPOSE 8080
HEALTHCHECK --interval=20s --timeout=3s --start-period=15s \
  CMD python -c "import urllib.request as r; r.urlopen('http://localhost:8080/health').read()" || exit 1
ENTRYPOINT ["/usr/bin/tini", "--"]
# -w 1, and Cloud Run's concurrency 1: one delivery at a time. -t 600: a delivery ends inside the push subscription's
# 600 s ack deadline (worker.ACK_DEADLINE_S: it drains after WORK_BUDGET_S, and the step running then ends within
# STEP_MAX_S).
CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", "-w", "1", "-b", "0.0.0.0:8080", "-t", "600", \
     "--access-logfile", "-", "main:app"]
