# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libespnow case search (evidence/c3-snowball-02): the stated input domain is what the search
configuration enforces. Read from the sources (case_search.py and wave48_callbacks.py import
Unicorn at load), so this runs without the oracle's dependencies.

- the OS adapter pointer (arena +0x840), the g_wifi_nvs pointer (+0x810), the OS adapter jump
  table (+0x2400..) and the CCMP tables are never mutated to NULL (esp_wifi_init installs them);
- every model tag of wave48_callbacks.py (values that switch the fixture's callback model) lies in
  the range a mutation may never write;
- wave48 replays its searched cases from espnow_cases/, and verify.py binds them into receipts."""
import ast
import re
import unittest
from pathlib import Path

RV = Path(__file__).resolve().parent.parent / "oracle" / "rv32"


def class_assigns(source, cls):
    tree = ast.parse(source)
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls)
    return {t.id: ast.literal_eval(s.value) for s in node.body if isinstance(s, ast.Assign)
            for t in s.targets if isinstance(t, ast.Name)}


class EspnowSearchDomainTest(unittest.TestCase):
    def setUp(self):
        self.cfg = class_assigns((RV / "case_search.py").read_text(), "EspnowConfig")

    def test_abi_words_never_become_null(self):
        never = self.cfg["ABI_NEVER_NULL"]
        covered = lambda off: any(lo <= off < hi for lo, hi in never)
        for off in (0x810, 0x840, 0x2400, 0x25fc, 0x37c0, 0x3f40):
            self.assertTrue(covered(off), hex(off))
        # g_osi_funcs_p's table, as wave48.py lays it out: osi_tbl = arena + 0x2400, 128 slots.
        wave48 = (RV / "case_families" / "wave48.py").read_text()
        self.assertIn("osi_tbl = arena + 0x2400", wave48)
        self.assertIn("for i in range(128)", wave48)

    def test_model_tags_are_never_written(self):
        callbacks = (RV / "wave48_callbacks.py").read_text()
        tags = [int(v, 16) for v in re.findall(r"^\w+_TAG = (0x[0-9a-f]+)$", callbacks, re.M)]
        self.assertGreaterEqual(len(tags), 4)
        for tag in tags:
            self.assertTrue(any(lo <= tag and (tag | 0xffff) < hi for lo, hi in self.cfg["SEQ_TAGS"]), hex(tag))

    def test_time_capped_search_writes_no_pool(self):
        # The manifest's espnow entries pass --require-iteration-bound: a search the --seconds cap
        # ends early exits 2 before the pool write, so a regenerated pool never depends on host speed.
        source = (RV / "case_search.py").read_text()
        guard = source.index('if a.require_iteration_bound and r.get("stop") == "time":')
        self.assertLess(guard, source.index("if a.write and r[\"cases\"]:"))
        self.assertIn("raise SystemExit(2)", source[guard:guard + 400])
        self.assertIn('stop = "time"', source)

    def test_pool_is_replayed_and_bound(self):
        targets = (RV / "targets.py").read_text()
        self.assertRegex(targets, r'"wave48": "espnow_cases"')
        verify = (RV / "verify.py").read_text()
        self.assertIn('HERE / "espnow_cases" / f"{args.name}.json"', verify)
        self.assertIn('HERE / "wave48_callbacks.py"', verify)


if __name__ == "__main__":
    unittest.main()
