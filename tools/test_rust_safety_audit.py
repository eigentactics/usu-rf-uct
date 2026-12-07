#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: the Rust libnet80211 safety posture only improves (tools/rust_safety_audit.py)."""
import json
import unittest

import rust_safety_audit as audit


class RustSafetyRatchet(unittest.TestCase):
    def test_tree_is_within_the_baseline(self):
        self.assertEqual(audit.check(audit.report(), json.loads(audit.BASELINE.read_text())), [])

    def test_counts_safety_comments_near_the_block(self):
        text = "\n".join([
            "#![deny(clippy::indexing_slicing)]",
            "// SAFETY: the caller passes a valid frame.",
            "let a = unsafe { read(p) };",
            "let c = 1;",
            "let d = 2;",
            "let e = 3;",
            "let f = 4;",
            "let b = unsafe { read(q) }; // too far from the comment above",
        ])
        row = audit.module_posture(text)
        self.assertEqual((row["unsafe_blocks"], row["undocumented_unsafe"]), (2, 1))
        self.assertEqual(row["denies"], ["clippy::indexing_slicing"])

    def test_regressions_and_new_modules_fail(self):
        base = {"m.rs": {"undocumented_unsafe": 2, "denies": ["clippy::indexing_slicing"]}}
        worse = {"m.rs": {"undocumented_unsafe": 3, "denies": []}}
        self.assertEqual(len(audit.check(worse, base)), 2)
        better = {"m.rs": {"undocumented_unsafe": 0, "denies": ["clippy::indexing_slicing"]}}
        self.assertEqual(audit.check(better, base), [])
        new = {"n.rs": {"undocumented_unsafe": 1, "denies": []}}
        self.assertEqual(len(audit.check(new, {})), 2)


if __name__ == "__main__":
    unittest.main()
