#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The Rust libnet80211 Clippy findings only go down (tools/rust_clippy_audit.py).

The parsing and ratchet rules run in tier 1; the whole-crate sweep needs the pinned toolchain's
clippy component (tier 2, tools/_needs.py)."""
import json
import unittest

import _needs
_needs.guard_module(__name__)

import rust_clippy_audit as audit  # noqa: E402


def diagnostic(code, level="warning", file="src/m.rs", line=3, column=5):
    return json.dumps({"$message_type": "diagnostic", "level": level, "code": {"code": code},
                       "spans": [{"is_primary": True, "file_name": file, "line_start": line,
                                  "column_start": column}]})


class Parsing(unittest.TestCase):
    def test_keeps_lints_and_errors_and_drops_cfg_artifacts(self):
        stderr = "\n".join([
            diagnostic("clippy::indexing_slicing"),
            diagnostic("clippy::not_unsafe_ptr_arg_deref", level="error", line=9),
            diagnostic("dead_code", line=11),
            "warning: not json",
        ])
        findings, errors = audit.parse(stderr)
        self.assertEqual(sorted(f[3] for f in findings),
                         ["clippy::indexing_slicing", "clippy::not_unsafe_ptr_arg_deref"])
        self.assertEqual(errors, {"clippy::not_unsafe_ptr_arg_deref"})

    def test_a_site_seen_under_several_cfgs_counts_once(self):
        finding = ("m.rs", 3, 5, "clippy::indexing_slicing", "warning")
        summary = audit.summarize([("a", 0, {finding}, set()), ("b", 1, {finding}, set())], ["m.rs", "n.rs"])
        self.assertEqual(summary["modules"], {"m.rs": {"clippy::indexing_slicing": 1}, "n.rs": {}})
        self.assertEqual(summary["failing_ports"], ["b"])


class Ratchet(unittest.TestCase):
    BASE = {"modules": {"m.rs": {"clippy::arithmetic_side_effects": 2}, "n.rs": {}},
            "failing_ports": ["a"], "error_lints": ["clippy::not_unsafe_ptr_arg_deref"]}

    def test_improvement_passes(self):
        better = {"modules": {"m.rs": {"clippy::arithmetic_side_effects": 1}, "n.rs": {}}, "failing_ports": []}
        self.assertEqual(audit.check(better, self.BASE), [])

    def test_rise_in_a_known_module_fails(self):
        worse = {"modules": {"m.rs": {"clippy::arithmetic_side_effects": 3},
                             "n.rs": {"clashing_extern_declarations": 1}}, "failing_ports": ["a"]}
        self.assertEqual(len(audit.check(worse, self.BASE)), 2)

    def test_new_failing_port_fails(self):
        swapped = {"modules": self.BASE["modules"], "failing_ports": ["b"]}
        self.assertEqual(len(audit.check(swapped, self.BASE)), 1)

    def test_new_module_must_be_free_of_panic_input_and_error_lints(self):
        new = {"modules": {**self.BASE["modules"],
                           "o.rs": {"clippy::unwrap_used": 1, "clippy::not_unsafe_ptr_arg_deref": 1,
                                    "clippy::collapsible_if": 1}},
               "failing_ports": ["a"]}
        problems = audit.check(new, self.BASE)
        self.assertEqual(len(problems), 1)
        self.assertIn("not_unsafe_ptr_arg_deref", problems[0])
        self.assertNotIn("collapsible_if", problems[0])


class Sweep(unittest.TestCase):
    def test_tree_is_within_the_baseline(self):
        self.assertEqual(audit.check(audit.sweep(), json.loads(audit.BASELINE.read_text())), [])


_needs.apply(globals())

if __name__ == "__main__":
    unittest.main()
