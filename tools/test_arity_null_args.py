# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import importlib.util
import sys
import types
import unittest
from pathlib import Path

# Load by path: putting rv32-capacity on sys.path would shadow the stdlib `queue` (it has its own
# queue.py) for every later test in the run.
_spec = importlib.util.spec_from_file_location(
    "arity_null_args", Path(__file__).resolve().parent / "rv32-capacity/arity_null_args.py")
nulls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nulls)


class ArityNullArgsTest(unittest.TestCase):
    def setUp(self):
        self.saved = {k: sys.modules.get(k) for k in ("t_reg_a", "t_reg_b")}

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v

    def module(self, name, **attrs):
        sys.modules[name] = types.SimpleNamespace(**attrs)

    def test_unlisted_body_is_untouched(self):
        raw = [1, 2, 3, 4]
        nulls.apply("not_a_listed_body_xyz", 0, raw)
        self.assertEqual(raw, [1, 2, 3, 4])
        self.assertEqual(nulls.fill("not_a_listed_body_xyz", 0, b"ab", [0] * 6), b"ab")

    def test_registries_merge_and_missing_modules_are_skipped(self):
        self.module("t_reg_a", NULL_ARGS={"f": (1, 2)}, NULL_CASES_BY_BODY={"f": ((5, 6),)})
        self.module("t_reg_b", PTR_FILL=frozenset({"g"}))
        args, by_body, fill = nulls._load(("t_reg_a", "t_reg_b", "t_reg_missing_module"))
        self.assertEqual(args, {"f": (1, 2)})
        self.assertEqual(by_body, {"f": ((5, 6),)})
        self.assertEqual(fill, frozenset({"g"}))

    def test_a_body_in_two_registries_is_an_error(self):
        self.module("t_reg_a", NULL_ARGS={"f": (0,)})
        self.module("t_reg_b", PTR_FILL=frozenset({"f"}))
        with self.assertRaises(ValueError):
            nulls._load(("t_reg_a", "t_reg_b"))

    def test_apply_uses_the_case_pairs(self):
        saved = nulls.NULL_ARGS, nulls.NULL_CASES_BY_BODY
        try:
            nulls.NULL_ARGS, nulls.NULL_CASES_BY_BODY = {"f": (0, 2)}, {}
            got = {}
            for idx in range(12):
                raw = [9, 9, 9]
                nulls.apply("f", idx, raw)
                got[idx] = raw
            self.assertEqual(got[0], [0, 9, 9])
            self.assertEqual(got[3], [0, 9, 9])
            self.assertEqual(got[4], [9, 9, 0])
            self.assertEqual(got[1], [9, 9, 9])
        finally:
            nulls.NULL_ARGS, nulls.NULL_CASES_BY_BODY = saved


if __name__ == "__main__":
    unittest.main()
