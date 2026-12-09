"""A stand-in for the Firestore calls the casework worker makes, for its local run (python worker.py --case ...) and its
tests (commands/tests/test_case_worker.py): collection(name).document(id) refs with get(transaction=), set, update and
delete, and a transaction whose writes apply together when the function it runs returns, and not at all when it raises.
update() on a missing document raises, as Firestore's NotFound does.

LocalStore(path) keeps its documents in a JSON file, written after every change, so a second process (the local run's
resume) reads what the first wrote; LocalStore() keeps them in memory. A datetime is kept as {"$time": its ISO form}.
Nothing here is imported by the service itself.
"""
from __future__ import annotations

import copy
import json
import threading
from datetime import datetime
from pathlib import Path


def _dump(value):
    if isinstance(value, datetime):
        return {"$time": value.isoformat()}
    if isinstance(value, dict):
        return {k: _dump(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_dump(v) for v in value]
    return value


def _load(value):
    if isinstance(value, dict):
        if set(value) == {"$time"}:
            return datetime.fromisoformat(value["$time"])
        return {k: _load(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_load(v) for v in value]
    return value


class Snap:
    def __init__(self, id_, data):
        self.id, self._d, self.exists = id_, data, data is not None

    def to_dict(self):
        return copy.deepcopy(self._d)


class Ref:
    def __init__(self, store, path):
        self.store, self.path, self.id = store, path, path.rsplit("/", 1)[-1]

    def get(self, transaction=None):
        with self.store.lock:
            return Snap(self.id, copy.deepcopy(self.store.docs.get(self.path)))

    def set(self, data, merge=False):
        self.store.apply([("set", self, data, merge)])

    def update(self, fields):
        self.store.apply([("update", self, fields, False)])

    def delete(self):
        self.store.apply([("delete", self, None, False)])

    def collection(self, name):
        return Collection(self.store, f"{self.path}/{name}")


class Collection:
    def __init__(self, store, path):
        self.store, self.path = store, path

    def document(self, id_):
        return Ref(self.store, f"{self.path}/{id_}")


class Transaction:
    def __init__(self, store):
        self.store, self.ops = store, []

    def set(self, ref, data, merge=False):
        self.ops.append(("set", ref, data, merge))

    def update(self, ref, fields):
        self.ops.append(("update", ref, fields, False))

    def delete(self, ref):
        self.ops.append(("delete", ref, None, False))

    def commit_once(self, fn):
        """fn(self), then its writes, together; a raise writes nothing. One attempt: nothing here contends."""
        with self.store.lock:
            out = fn(self)
            self.store.apply(self.ops)
            return out


class LocalStore:
    def __init__(self, path: str | None = None):
        self.path, self.lock, self.writes = (Path(path) if path else None), threading.RLock(), []
        self.docs = _load(json.loads(self.path.read_text(encoding="utf-8"))) if self.path and self.path.exists() else {}

    def collection(self, name):
        return Collection(self, name)

    def transaction(self):
        return Transaction(self)

    def apply(self, ops) -> None:
        with self.lock:
            for op, ref, data, merge in ops:
                if op == "update" and ref.path not in self.docs:
                    raise KeyError(f"no document to update: {ref.path}")
                if op == "delete":
                    self.docs.pop(ref.path, None)
                elif op == "set" and not (merge and ref.path in self.docs):
                    self.docs[ref.path] = copy.deepcopy(dict(data))
                else:
                    self.docs[ref.path].update(copy.deepcopy(dict(data)))
                self.writes.append((op, ref.path))
            if ops and self.path:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text(json.dumps(_dump(self.docs), indent=1, sort_keys=True), encoding="utf-8")

    def doc(self, path: str) -> dict | None:
        """One document by its path, for a reader: a copy, or None."""
        with self.lock:
            return copy.deepcopy(self.docs.get(path))
