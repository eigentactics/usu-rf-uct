# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: terminal C3 dispositions (tools/c3_dispositions.py): supersession order, schemas, withdrawals."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import c3_dispositions as cd  # noqa: E402
finally:
    sys.path.pop(0)


def write(root, rel, data):
    path = root / "evidence" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


class Terminal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        write(root, "s1/dispositions.json", {"archive": "libx.a", "date": "2026-12-17", "bodies": {
            "a": {"disposition": "no-c3-caller"}, "b": {"disposition": "no-c3-caller"},
            "c": {"disposition": "no-c3-caller"}, "d": {"disposition": "no-c3-caller", "member": "m.o"},
            "f": {"disposition": "disabled-by-esp-idf"}}})
        # later date, earlier path: supersedes by date; "now" strings are cut at the first space
        write(root, "a0/dispositions-supersede-01.json", {"archive": "libx.a", "date": "2026-12-18", "bodies": {
            "b": {"was": "no-c3-caller", "now": "rig-gap"},
            "c": {"was": "x", "now": "no-c3-caller (restored; proposal)"}}})
        # snowball-08 libpp shape: the body table under "dispositions"; and a withdrawal
        write(root, "s9/dispositions.json", {"archive": "liby.a", "date": "2026-12-19", "dispositions": {
            "e": {"now": "no-c3-caller"}}})
        write(root, "s9/x/dispositions.json", {"archive": "libx.a", "date": "2026-12-20", "bodies": {},
                                              "withdrawn": {"a": {"withdrawn_disposition": "no-c3-caller"}}})
        self.table = cd.load(root)

    def tearDown(self):
        self.tmp.cleanup()

    def t(self, key, archive="libx.a"):
        return cd.terminal(key, {"archive": archive}, self.table)

    def test_order_and_shapes(self):
        self.assertEqual(self.t("a"), "withdrawn")
        self.assertEqual(self.t("b"), "rig-gap")
        self.assertEqual(self.t("c"), "no-c3-caller")
        self.assertEqual(self.t("e", "liby.a"), "no-c3-caller")
        self.assertIsNone(self.t("e"))
        self.assertIsNone(self.t("zz"))

    def test_alias_keys_match_member(self):
        self.assertEqual(self.t("d@m.o"), "no-c3-caller")
        self.assertIsNone(self.t("d@other.o"))

    def test_no_caller_keys(self):
        ledger = {"entries": {"a": {"archive": "libx.a"}, "c": {"archive": "libx.a"}, "e": {"archive": "liby.a"},
                              "e2": {}}}
        self.assertEqual(cd.no_caller_keys(ledger, self.table), {"c", "e"})

    def test_not_default_keys(self):
        ledger = {"entries": {"b": {"archive": "libx.a"}, "c": {"archive": "libx.a"}, "f": {"archive": "libx.a"}}}
        self.assertEqual(cd.not_default_keys(ledger, self.table), {"c", "f"})
        self.assertEqual(cd.no_caller_keys(ledger, self.table), {"c"})
        self.assertEqual(cd.no_caller_keys(ledger, self.table, ("rig-gap",)), {"b"})

    def test_repository_files_parse(self):
        table = cd.load()
        self.assertTrue(any(v[-1][0] == cd.NO_CALLER for v in table.values()))


if __name__ == "__main__":
    unittest.main()
