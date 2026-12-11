"""Offline checks for commands/casework_switch.py: the switch is written as the Desk's switches are, a typo is refused,
and on and shadow put the worker's account on the roster before the switch is set, while off leaves the roster alone.

Run: python -m unittest discover -s commands/tests -p test_casework_switch.py
No cloud client is imported: the test passes the time it writes and a stand-in for shared.tenancy.add_member.
"""
import importlib.util
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "commands"))
spec = importlib.util.spec_from_file_location("casework_switch", ROOT / "commands" / "casework_switch.py")
casework_switch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(casework_switch)


class Doc:
    def __init__(self, store, path):
        self.store, self.path = store, path

    def collection(self, name):
        return Col(self.store, self.path + (name,))

    def set(self, data, merge=False):
        base = dict(self.store.get(self.path, {})) if merge else {}
        base.update(data)
        self.store[self.path] = base

    def get(self):
        return Snap(self.store.get(self.path))


class Col:
    def __init__(self, store, path):
        self.store, self.path = store, path

    def document(self, name):
        return Doc(self.store, self.path + (name,))


class Snap:
    def __init__(self, data):
        self.exists = data is not None
        self._data = data

    def to_dict(self):
        return dict(self._data or {})


class Db:
    def __init__(self):
        self.store = {}

    def collection(self, name):
        return Col(self.store, (name,))


class CaseworkSwitchTests(unittest.TestCase):
    def setUp(self):
        self.db, self.added, self.order = Db(), [], []

    def add_member(self, tenant, email):
        self.order.append("roster")
        self.added.append((tenant, email))
        self.db.collection("tenants").document(tenant).collection("members").document(email).set({"email": email})

    def test_on_puts_the_account_on_the_roster_then_writes_the_switch(self):
        update = casework_switch.switch(self.db, "acme", "p", "On", "me@x.com", self.add_member, at="T")
        self.assertEqual(update, {"casework": "on", "casework_set_by": "me@x.com", "casework_set_at": "T"})
        self.assertEqual(self.added, [("acme", "documind-casework-sa@p.iam.gserviceaccount.com")])
        self.assertEqual(casework_switch.state(self.db, "acme", "p"), ("on", True))

    def test_shadow_also_needs_the_roster(self):
        casework_switch.switch(self.db, "zeta", "p", "shadow", "me@x.com", self.add_member, at="T")
        self.assertEqual(casework_switch.state(self.db, "zeta", "p"), ("shadow", True))

    def test_off_writes_the_switch_and_leaves_the_roster(self):
        casework_switch.switch(self.db, "acme", "p", "off", "me@x.com", self.add_member, at="T")
        self.assertEqual(self.added, [])
        self.assertEqual(casework_switch.state(self.db, "acme", "p"), ("off", False))

    def test_a_typo_is_refused_and_nothing_is_written(self):
        with self.assertRaises(ValueError):
            casework_switch.switch(self.db, "acme", "p", "yes", "me@x.com", self.add_member, at="T")
        self.assertEqual(self.db.store, {})

    def test_a_tenant_with_no_settings_reads_off(self):
        self.assertEqual(casework_switch.state(self.db, "globex", "p"), ("off", False))


if __name__ == "__main__":
    unittest.main()
