# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Controls for domain_overrides.json twins (audit A-1222-full; targets._override_twins and targets.cases).

- "twin_zero" still gives one twin with the named words cleared.
- "twins" gives one twin per item: words set little-endian, arguments replaced when given.
- Fail closed: a twin word outside the case memory, a value wider than its length, or a twin without a
  "why" raises.
- targets.cases (with a stub stream): the original case is labelled with the entry's reason, each twin
  runs after every other case, carries no beyond-domain label of its own, and keeps the case's extras;
  "label": false keeps the original in domain; a digest mismatch still raises.
"""
import queue as _stdlib_queue
import sys
import unittest
from pathlib import Path

# oracle/rv32 has its own queue.py: import from it, then restore sys.path and the stdlib queue so no later
# test sees either (tools/test_no_syspath_leak.py)
_saved_path = list(sys.path)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "oracle/rv32"))
try:
    import domain_label  # noqa: E402
    import targets as T  # noqa: E402
    import caller_domain  # noqa: E402,F401  (targets.cases imports it lazily; load it while the path is set)
finally:
    sys.path[:] = _saved_path
    sys.modules["queue"] = _stdlib_queue

A = 0x400000


class Mem(bytes):
    pass


class OverrideTwins(unittest.TestCase):
    def test_twin_zero_and_twins(self):
        entry = {"twin_zero": [[A + 16, 4]],
                 "twins": [{"set": [[A + 4, 1, 7], [A + 8, 4, 0x3001]], "why": "w"},
                           {"set": [], "args": [1, -1], "why": "a"}]}
        out = T._override_twins("x", 0, entry, A, 64)
        self.assertEqual(out[0], {"set": [(16, 4, 0)], "args": None})
        self.assertEqual(out[1], {"set": [(4, 1, 7), (8, 4, 0x3001)], "args": None})
        self.assertEqual(out[2], {"set": [], "args": [1, 0xFFFFFFFF]})

    def test_fail_closed(self):
        with self.assertRaises(ValueError):
            T._override_twins("x", 0, {"twins": [{"set": [[A + 62, 4, 1]], "why": "w"}]}, A, 64)
        with self.assertRaises(ValueError):
            T._override_twins("x", 0, {"twins": [{"set": [[A, 1, 256]], "why": "w"}]}, A, 64)
        with self.assertRaises(ValueError):
            T._override_twins("x", 0, {"twins": [{"set": [[A, 1, 1]]}]}, A, 64)
        with self.assertRaises(ValueError):
            T._override_twins("x", 0, {"twin_zero": [[A - 4, 4]]}, A, 64)

    def _run(self, table, stream):
        import json
        import tempfile
        saved = (T.DOMAIN_OVERRIDES, T._cases_unlabelled)
        with tempfile.TemporaryDirectory() as d:
            # targets.cases reads the table next to targets.py: point it at a temporary file instead
            path = Path(d) / "overrides.json"
            path.write_text(json.dumps(table))
            T.DOMAIN_OVERRIDES = str(path)
            T._cases_unlabelled = lambda *a, **k: iter(stream)
            try:
                return list(T.cases("body", A, None, None, None))
            finally:
                T.DOMAIN_OVERRIDES, T._cases_unlabelled = saved

    def test_cases_label_and_twins(self):
        m0 = Mem(bytes(16))
        m1 = Mem(bytes([0xff] * 16))
        m1.ret_by_cb = {"cb": [1]}
        m1.__dict__[domain_label.KEY] = "screen label"
        stream = [((1,), m0), ((2,), m1)]
        d1 = T.case_digest((2,), m1)
        table = {"body": {"1": {"sha256": d1, "reason": "out", "twins": [
            {"set": [[A, 4, 3]], "args": [5], "why": "in"}]}}}
        out = self._run(table, stream)
        self.assertEqual(len(out), 3)
        self.assertIsNone(domain_label.reason_of(out[0][1]))
        self.assertEqual(domain_label.reason_of(out[1][1]), "out")
        args, twin = out[2]
        self.assertEqual(tuple(args), (5,))
        self.assertEqual(bytes(twin)[:4], (3).to_bytes(4, "little"))
        self.assertEqual(bytes(twin)[4:], bytes([0xff] * 12))
        self.assertIsNone(domain_label.reason_of(twin))
        self.assertEqual(twin.ret_by_cb, {"cb": [1]})
        # "label": false keeps the original unlabelled
        table["body"]["1"]["label"] = False
        m1.__dict__.pop(domain_label.KEY)
        table["body"]["1"]["sha256"] = T.case_digest((2,), m1)
        out = self._run(table, stream)
        self.assertIsNone(domain_label.reason_of(out[1][1]))
        self.assertEqual(len(out), 3)
        # a changed case fails closed
        table["body"]["1"]["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            self._run(table, stream)


if __name__ == "__main__":
    unittest.main()
