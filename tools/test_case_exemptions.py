# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""case_exemptions.one_way_sites: beyond-domain sites need no exemption (2026-11-30, sc_add_bss)."""
import sys
import unittest
from pathlib import Path

import importlib.util
import queue as _stdlib_queue

# case_exemptions puts rv32-capacity on sys.path when imported, and rv32-capacity has its own
# queue.py: left in place it shadows the stdlib queue for every later test in the run (the
# gate failure of fe2c46dc). Load it by path, then undo both side effects.
_saved_path = list(sys.path)
_spec = importlib.util.spec_from_file_location(
    "case_exemptions", Path(__file__).resolve().parent / "rv32-capacity" / "case_exemptions.py")
case_exemptions = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(case_exemptions)
sys.path[:] = _saved_path
sys.modules["queue"] = _stdlib_queue


class OneWaySites(unittest.TestCase):
    def test_beyond_domain_site_is_not_an_exemption(self):
        # sc_add_bss's receipt shape: 0x2c one-way in fixtures, 0x32 completed only beyond domain.
        receipt = {"conditional_branch_edges": {"0x0": ["0x134", "0x4"], "0x2c": ["0x2e"], "0x32": ["0x34"]},
                   "beyond_domain_sites": {"0x32": {"outcomes": ["0x64"], "reasons": ["NULL OSI adapter"]}}}
        missing, beyond = case_exemptions.one_way_sites(receipt)
        self.assertEqual(missing, {0x2c: {0x2e}})
        self.assertEqual(beyond, {0x32})

    def test_site_reached_only_beyond_domain_one_way_needs_an_exemption(self):
        # KISS_Find_channel_end 0x10c (2026-12-19): no in-domain case reaches the site; a labelled
        # case reaches one outcome. In-domain plus labelled is still one outcome: keep the exemption.
        receipt = {"conditional_branch_edges": {"0x10c": []},
                   "beyond_domain_sites": {"0x10c": {"outcomes": ["0x110"], "reasons": ["stub result"]}}}
        missing, beyond = case_exemptions.one_way_sites(receipt)
        self.assertEqual(missing, {0x10c: set()})
        self.assertEqual(beyond, set())

    def test_two_way_and_negative_sites_are_ignored(self):
        receipt = {"conditional_branch_edges": {"0x10": ["0x12", "0x20"], "-0x4": ["0x0"]}}
        self.assertEqual(case_exemptions.one_way_sites(receipt), ({}, set()))


if __name__ == "__main__":
    unittest.main()
