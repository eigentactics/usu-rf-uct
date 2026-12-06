#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The test-requirement table (_needs.py) names real tests, every listed module is wired to it,
and a requirement that is met never skips anything."""
import ast
import unittest
from pathlib import Path
from unittest import mock

import _needs

HERE = Path(__file__).resolve().parent


def classes(module):
    tree = ast.parse((HERE / f"{module}.py").read_text())
    return {n.name: {f.name for f in n.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
            for n in tree.body if isinstance(n, ast.ClassDef)}


class NeedsTable(unittest.TestCase):
    def test_every_entry_names_a_real_module_class_and_test(self):
        for module, rows in _needs.NEEDS.items():
            self.assertTrue((HERE / f"{module}.py").is_file(), module)
            found = classes(module)
            for selector, kind, paths in rows:
                self.assertIn(kind, _needs.KINDS, (module, selector))
                if selector == "*":
                    continue
                cls, _, test = selector.partition(".")
                self.assertIn(cls, found, (module, selector))
                if test:
                    self.assertIn(test, found[cls], (module, selector))

    def test_every_listed_module_calls_the_guards(self):
        for module in _needs.NEEDS:
            text = (HERE / f"{module}.py").read_text()
            self.assertIn("_needs.guard_module(__name__)", text, module)
            self.assertIn("_needs.apply(globals())", text, module)

    def test_private_evidence_paths_are_not_published(self):
        # tier-4 data must be absent from the public tree; if it ever appears, the table is wrong
        for module, rows in _needs.NEEDS.items():
            for selector, kind, paths in rows:
                if kind == "private":
                    self.assertTrue(_needs.missing(kind, paths), (module, selector, paths))

    def test_met_requirement_does_not_skip(self):
        class Case(unittest.TestCase):
            def test_a(self):
                pass
        ns = {"__name__": "fake", "Case": Case}
        with mock.patch.dict(_needs.NEEDS, {"fake": [("Case.test_a", "private", ["tools/_needs.py"])]}):
            _needs.apply(ns)
        self.assertFalse(getattr(ns["Case"].test_a, "__unittest_skip__", False))
        with mock.patch.dict(_needs.NEEDS, {"fake": [("Case.test_a", "private", ["no/such/file"])]}):
            _needs.apply(ns)
        self.assertTrue(ns["Case"].test_a.__unittest_skip__)
        self.assertIn("tier 4", ns["Case"].test_a.__unittest_skip_why__)

    def test_stale_selector_fails_loudly(self):
        with mock.patch.dict(_needs.NEEDS, {"fake": [("Gone", "private", ["no/such/file"])]}):
            with self.assertRaises(KeyError):
                _needs.apply({"__name__": "fake"})


if __name__ == "__main__":
    unittest.main()
