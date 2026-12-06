# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0

import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location(
    "select_c3_rust", Path(__file__).with_name("select-c3-rust.py"))
selector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(selector)


class SelectC3RustTest(unittest.TestCase):
    def test_intersects_reach_with_static_path_and_groups_members(self):
        c_entries = {
            "kept": {"coverage": "whole", "member": "large.o"},
            "no_path": {"coverage": "whole", "member": "large.o"},
            "wrong_workload": {"coverage": "whole", "member": "small.o"},
            "candidate_c": {"coverage": "candidate", "member": "large.o"},
            "already_rust": {"coverage": "whole", "member": "small.o"},
        }
        receipts = [
            {"ledger_key": name, "observations": [{"workload": workload}]}
            for name, workload in {
                "kept": "candidates-01/run",
                "no_path": "candidates-01/run",
                "wrong_workload": "candidates-02/run",
                "candidate_c": "candidates-01/run",
                "already_rust": "candidates-01/run",
            }.items()
        ]
        preflight = {"functions": {
            "kept": {"linked_path": True},
            "no_path": {"linked_path": False},
            "wrong_workload": {"linked_path": True},
            "candidate_c": {"linked_path": True},
            "already_rust": {"linked_path": True},
        }}
        self.assertEqual(
            selector.select(c_entries, {"already_rust": {}}, receipts, preflight),
            {"large.o": ["kept"]})

    def test_completed_audit_rows_default_to_linked(self):
        c = {"body": {"coverage": "whole", "member": "one.o"}}
        receipts = [{"ledger_key": "body",
                     "observations": [{"workload": "candidates-01/run"}]}]
        self.assertEqual(selector.select(c, {}, receipts, {"functions": {"body": {}}}),
                         {"one.o": ["body"]})


if __name__ == "__main__":
    unittest.main()
