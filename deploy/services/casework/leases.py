"""The casework worker's leases (the Case Room report's Phase 3), in the Google Chat bridge's claims pattern
(services/gchat/claims.py, workshop lesson 10.4): one document a case, casework_leases/{key}, where key is the board's
own hash of the tenant and the case (commands/case_board.case_key), in the default database beside the case files and
the case queue. Pub/Sub delivers at least once, and a person may sign twice, so two deliveries of one case can arrive
together: the lease lets one of them run it, and a worker that dies lets go of it by not renewing.

A lease holds {tenant, case_id, state, owner, attempts, failures, leased_at, created_at, drain, granted, spent, view,
handover}: the case's tenant and id, and no fact, note, figure or name.

    take(key, tenant, case_id, owner)    in a transaction: "working" when this delivery may run the case, its attempt
                                         counted; "busy" while another delivery holds a lease renewed within LEASE_S;
                                         "done" once the case has ended. A lease left unrenewed for LEASE_S is a dead
                                         worker's, and the next delivery takes it over
    renew(key, owner, fields)            a step's heartbeat, with the case's running totals: the lease as it now is, or
                                         None when another delivery has taken it over (this one then drains)
    release(key, owner, state, fields)   "idle" (the case waits for a person or a message) or "done"; a lease another
                                         delivery took over is left to it
    drain(key, tenant, case_id, why)     a drain asked for: the delivery running the case stops at its next step, and a
                                         case at rest stays there until a resume clears it

LEASE_S outlasts a step (a role's slice is 100 s of model time at most, commands/case_room.py's SLICES) and is under
the push subscription's ack deadline, so Pub/Sub delivers a dead worker's message again only after its lease expired.

google-cloud-firestore is imported only inside _transactional(), so the module imports without it. A stand-in store's
transaction (services/casework/store.py, for the local run and the tests) runs a function once and applies its writes.
"""
from __future__ import annotations

from datetime import datetime, timezone

COLLECTION = "casework_leases"
LEASE_S = 300                   # a lease renewed less recently than this is a dead worker's
STATES = ("working", "idle", "done")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _transactional(fn):
    """fn(transaction), run in one Firestore transaction and again until it commits (firestore.transactional). A
    stand-in store's transaction says how it runs one (commit_once)."""
    def run(tx):
        if hasattr(tx, "commit_once"):
            return tx.commit_once(fn)
        from google.cloud import firestore
        return firestore.transactional(fn)(tx)
    return run


def _age(value, now: datetime) -> float:
    return (now - value).total_seconds() if isinstance(value, datetime) else float("inf")


def _ref(db, key: str):
    return db.collection(COLLECTION).document(key)


def take(key: str, tenant: str, case_id: str, owner: str, db) -> dict:
    """{"state": working, busy or done, "attempts": n, "record": the lease before this call, "took_over": whether a
    dead worker's lease was taken}."""
    ref, now = _ref(db, key), _now()

    @_transactional
    def _tx(tx) -> dict:
        snap = ref.get(transaction=tx)
        rec = (snap.to_dict() or {}) if snap.exists else {}
        attempts = int(rec.get("attempts") or 0)
        if rec.get("state") == "done":
            return {"state": "done", "attempts": attempts, "record": rec, "took_over": False}
        held = rec.get("state") == "working" and rec.get("owner") not in (None, owner)
        if held and _age(rec.get("leased_at"), now) < LEASE_S:
            return {"state": "busy", "attempts": attempts, "record": rec, "took_over": False}
        attempts += 1
        tx.set(ref, {**rec, "tenant": tenant, "case_id": case_id, "state": "working", "owner": owner,
                     "attempts": attempts, "leased_at": now, "created_at": rec.get("created_at") or now})
        return {"state": "working", "attempts": attempts, "record": rec, "took_over": held}

    return _tx(db.transaction())


def renew(key: str, owner: str, fields: dict, db) -> dict | None:
    """The lease after this heartbeat, or None when it is no longer this delivery's."""
    ref, now = _ref(db, key), _now()

    @_transactional
    def _tx(tx):
        snap = ref.get(transaction=tx)
        rec = (snap.to_dict() or {}) if snap.exists else {}
        if rec.get("state") != "working" or rec.get("owner") != owner:
            return None
        upd = {**fields, "leased_at": now}
        tx.update(ref, upd)
        return {**rec, **upd}

    return _tx(db.transaction())


def release(key: str, owner: str, state: str, fields: dict, db) -> bool:
    """Let go of the lease, as idle or done, with the case's totals; False when it was not this delivery's to let go."""
    if state not in ("idle", "done"):
        raise ValueError("a lease is released idle or done")
    ref = _ref(db, key)

    @_transactional
    def _tx(tx) -> bool:
        snap = ref.get(transaction=tx)
        rec = (snap.to_dict() or {}) if snap.exists else {}
        if rec.get("state") != "working" or rec.get("owner") != owner:
            return False
        tx.update(ref, {**fields, "state": state, "owner": None, "leased_at": None})
        return True

    return _tx(db.transaction())


def drain(key: str, tenant: str, case_id: str, why: str, db) -> dict:
    """Ask for a drain: the lease as it was before. Working: a delivery runs the case, and stops at its next step. At
    rest: the case's view says drained. Done: nothing is left to drain, and nothing changes. A case never leased gets a
    resting lease that says so."""
    ref, now = _ref(db, key), _now()

    @_transactional
    def _tx(tx) -> dict:
        snap = ref.get(transaction=tx)
        rec = (snap.to_dict() or {}) if snap.exists else {}
        if rec.get("state") == "done":
            return rec
        upd = {"drain": why}
        if rec.get("state") != "working":
            upd["view"] = {**(rec.get("view") or {}), "stage": "drained", "stop": why}
        if rec:
            tx.update(ref, upd)
        else:
            tx.set(ref, {"tenant": tenant, "case_id": case_id, "state": "idle", "owner": None, "attempts": 0,
                         "leased_at": None, "created_at": now, **upd})
        return rec

    return _tx(db.transaction())
