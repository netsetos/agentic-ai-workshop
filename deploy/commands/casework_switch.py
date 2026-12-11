#!/usr/bin/env python3
"""The Case Room's switch for one tenant (11 December 2026): tenant_settings/{tenant}.casework, which the Desk reads to
offer "Start the Case Room" (services/chat/casework_desk.py) and the worker reads before it works a case
(commands/case_board.casework_mode), and the worker's account on the tenant's roster, which rag-api checks on every
search the Case Room's scouts make (services/casework/main.py). Before it, a lane planned and brought up with
CASEWORK=true has the worker and its accounts (terraform/casework.tf), and that make up deployed the API again, which
binds the worker's account as one of the API's callers (commands/lesson-12.2.sh).

    make casework-switch TENANT=acme               on: the account on acme's roster, then the switch
    make casework-switch TENANT=acme MODE=shadow   shadow: the worker works a case and hands nothing over
    make casework-switch TENANT=acme MODE=off      off: the switch alone; the account stays on the roster
    make casework-switch TENANT=acme MODE=         prints the switch and whether the account is on the roster

The switch is written as the Desk's own switches are (commands/desk_ops.set_switch): the value, who set it and when.
"""
from __future__ import annotations

import argparse
import sys

import case_board
import desk_ops


def account(project: str) -> str:
    """The casework worker's account (terraform/casework.tf)."""
    return f"documind-casework-sa@{project}.iam.gserviceaccount.com"


def state(db, tenant: str, project: str) -> tuple[str, bool]:
    """(the tenant's switch as the worker reads it, whether the worker's account is on the tenant's roster)."""
    snap = db.collection("tenant_settings").document(tenant).get()
    doc = (snap.to_dict() or {}) if snap.exists else {}
    member = db.collection("tenants").document(tenant).collection("members").document(account(project)).get()
    return case_board.casework_mode(tenant, doc), bool(member.exists)


def switch(db, tenant: str, project: str, mode: str, by: str, add_member, at=None) -> dict:
    """The switch set to `mode`, after the worker's account is put on the roster for on and shadow (add_member:
    shared.tenancy.add_member). Refuses a value the switch does not have: a typo must never read as off."""
    mode = (mode or "").strip().lower()
    if mode not in case_board.MODES:
        raise ValueError(f"MODE={mode!r}: one of {'|'.join(case_board.MODES)}")
    if mode != "off":
        add_member(tenant, account(project))
    if at is None:
        from google.cloud import firestore
        at = firestore.SERVER_TIMESTAMP
    update = {case_board.SWITCH: mode, f"{case_board.SWITCH}_set_by": by, f"{case_board.SWITCH}_set_at": at}
    db.collection("tenant_settings").document(tenant).set(update, merge=True)
    return update


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--tenant", required=True)
    ap.add_argument("--mode", help="on, shadow or off; omitted, the switch and the roster are printed")
    ap.add_argument("--by", help="who sets it (DOCUMIND_OPERATOR, else the gcloud account)")
    a = ap.parse_args(argv)
    desk_ops._prepare(a.project)
    from google.cloud import firestore
    from shared import tenancy
    db = firestore.Client(project=a.project)
    if a.mode is not None:
        try:
            switch(db, a.tenant, a.project, a.mode, a.by or desk_ops._operator(), tenancy.add_member)
        except ValueError as exc:
            print(f"refused: {exc}", file=sys.stderr)
            return 2
    mode, on_roster = state(db, a.tenant, a.project)
    print(f"{a.tenant}: casework={mode}; {account(a.project)} {'is' if on_roster else 'is NOT'} on the roster")
    if mode != "off" and not on_roster:
        print("   the Case Room's searches will be refused until it is: make casework-switch TENANT=" + a.tenant)
    return 0


if __name__ == "__main__":
    sys.exit(main())
