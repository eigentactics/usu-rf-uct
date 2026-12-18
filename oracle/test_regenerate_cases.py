#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier-1 tests for oracle/regenerate-cases.py: the documented dry-run on the committed manifest.

Run: python3 -B -m unittest discover -s oracle -p 'test_regenerate_cases.py'"""
import importlib.util
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SCRIPT = HERE / "regenerate-cases.py"


def load():
    spec = importlib.util.spec_from_file_location("regenerate_cases", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class PublicDryRunTest(unittest.TestCase):
    def test_documented_command_on_committed_manifest(self):
        # Exactly what README.md documents, from the repository root.
        r = subprocess.run(["oracle/regenerate-cases.py", "--dry-run"], cwd=REPO,
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        last = r.stdout.strip().splitlines()[-1]
        m = re.fullmatch(r"(\d+) step\(s\), 0 failed \(dry run\)", last)
        self.assertTrue(m, last)
        manifest = json.loads((HERE / "case-manifest.json").read_text())
        hand = sum(e["generator"] == "hand" for e in manifest["rv32"])
        self.assertIn(f"# {hand} hand-written RV32 case file(s) are shipped in the tree (not searched)", r.stdout)
        self.assertGreater(int(m.group(1)), 1000)

    def test_hand_case_with_null_seed_is_set_aside(self):
        mod = load()
        rows = [{"file": "mesh_cases/a.json", "function": "a", "generator": "hand", "seed": None},
                {"file": "mesh_cases/b.json", "function": "b", "generator": "case_search.py", "seed": 3},
                {"file": "mesh_cases/c.json", "function": "c", "generator": "case_search.py", "seed": 1}]
        cmds = list(mod.rv32_commands(rows))
        self.assertEqual(cmds[0], ["#", "1 hand-written RV32 case file(s) are shipped in the tree (not searched)"])
        seeds = [c[c.index("--seed") + 1] for c in cmds[1:]]
        self.assertEqual(seeds, ["1", "3"])

    def test_generator_command_lines_match_their_usage(self):
        mod = load()
        rows = [{"file": "ble_mesh_cases/x.json", "function": "rpr_link_open", "generator": "ble_mesh_search.py", "seed": 1}]
        (cmd,) = list(mod.rv32_commands(rows))
        entry = mod.ledger_entry("rpr_link_open")
        self.assertEqual(cmd[3:], ["rpr_link_open", entry["member"], str(mod.REPO / entry["source"]), "--seed", "1", "--write"])
        rows = [{"file": "mesh_cases/x.json", "function": "mesh_nwk_task_deinit", "generator": "mesh_cases.py", "seed": 7}]
        for cmd in mod.rv32_commands(rows):
            if cmd[0] != "#":
                self.assertIn("--seed", cmd)

    def test_tables_come_first_in_dependency_order(self):
        names = [Path(c[2]).name for _, c in load().table_commands(Path("x.elf"))]
        self.assertLess(names.index("calleeargs_live.py"), names.index("table_links.py"))
        self.assertLess(names.index("generate_rom_tables.py"), names.index("generate_rom_functions.py"))
        self.assertLess(names.index("generate_rom_functions.py"), names.index("classify_rom_exec.py"))

    def test_entry_args_pin_the_search_budget(self):
        # evidence/c3-snowball-02: an iteration-bound case_search.py run regenerates the same pool.
        mod = load()
        rows = [{"file": "espnow_cases/a.json", "function": "a", "generator": "case_search.py", "seed": 1,
                 "args": ["--iters", "20000", "--seconds", "1800"]},
                {"file": "espnow_cases/b.json", "function": "b", "generator": "case_search.py", "seed": 1}]
        cmds = {c[3]: c for c in mod.rv32_commands(rows)}
        self.assertEqual(cmds["a"][-4:], ["--iters", "20000", "--seconds", "1800"])
        self.assertEqual(cmds["b"][-1], "--write")
        with self.assertRaises(SystemExit):
            list(mod.rv32_commands([dict(rows[0], args="--iters 1")]))

    def test_committed_espnow_entries_are_iteration_bound(self):
        manifest = json.loads((HERE / "case-manifest.json").read_text())
        espnow = [e for e in manifest["rv32"] if e["file"].startswith("espnow_cases/")]
        self.assertTrue(espnow)
        for e in espnow:
            self.assertEqual(e.get("args"), ["--iters", "20000", "--seconds", "1800", "--require-iteration-bound"],
                             e["file"])

    def test_searched_case_without_seed_is_rejected(self):
        mod = load()
        rows = [{"file": "x_cases/a.json", "function": "a", "generator": "case_search.py", "seed": None}]
        with self.assertRaises(SystemExit) as cm:
            list(mod.rv32_commands(rows))
        self.assertIn("needs an integer seed", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
