# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""mesh_board_cases (c3-snowball-08 option ii): opt-in per body, appended after every other libmesh case."""
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import syspath_guard

with syspath_guard.rv32_capacity():
    import targets

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

RV32 = Path(__file__).resolve().parent / "rv32-capacity"


class OptIn(unittest.TestCase):
    def test_no_file_no_cases(self):
        base = [((1, 2), bytes(64))]
        with mock.patch.object(Path, "is_file", return_value=False):
            self.assertEqual(list(targets.mesh_board_cases("esp_mesh_free_context", base)), [])

    def test_every_case_file_names_a_libmesh_target(self):
        for path in sorted((RV32 / "mesh_board_cases").glob("*.json")) + sorted((RV32 / "mesh_ret_cases").glob("*.json")):
            data = json.loads(path.read_text())
            self.assertEqual(data["function"], path.stem)
            self.assertIn(path.stem, targets.TARGETS)
            self.assertIn(targets.TARGETS[path.stem][3], ("wave50", "wave51"))
            for case in data["cases"]:
                self.assertIn(case["base"], range(12))
                if path.parent.name == "mesh_board_cases":
                    self.assertTrue(case["provenance"]["round"])
                elif case.get("generator", "").startswith("hand"):
                    # a hand case (mesh-cases, 2026-12-22): a generic base with a coherent per-body state (arena
                    # diff, optional callee scripts), the arm it was written for and its in-domain reasons
                    self.assertTrue(case["credited"])
                    self.assertTrue(case["domain"])
                elif "ret_by_cb" in case:  # mesh_ret_cases: a generic base, no diff, one scripted callee
                    self.assertEqual(case["diff"], [])
                    self.assertEqual(len(case["ret_by_cb"]), 1)
                    self.assertTrue(case["domain"])
                else:  # a memcmp data case (tools/mesh_memcmp_search.py): one arena operand, no script
                    self.assertTrue(case["generator"].startswith("mesh_memcmp_search.py"))
                    self.assertTrue(case["diff"])
                    self.assertTrue(case["domain"])

    def test_board_cases_come_last(self):
        """The hook is the last case generator of the libmesh branch, so a body's earlier cases (and the
        callback state they leave) are byte-identical with or without a board-case file. Only the
        screen (i) twins follow (targets._w5x_stub_domain): copies of labelled cases, appended after
        all of them."""
        tree = ast.parse((RV32 / "targets.py").read_text())
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_cases")
        branch = next(n for n in ast.walk(fn) if isinstance(n, ast.If) and "wave50" in ast.unparse(n.test))
        mesh = next(n for n in branch.body if isinstance(n, ast.If) and "wave49" in ast.unparse(n.test))
        tail = [ast.unparse(s) for s in mesh.orelse]
        self.assertEqual(tail[-3:], ["yield from map(stub, mesh_board_cases(name, base))",
                                     "yield from map(stub, mesh_ret_cases(name, base))", "yield from stub.twins"])

    def test_cases_identical_without_file(self):
        """Full case list of a libmesh body with no board-case file equals the list with the hook stubbed."""
        name = next(n for n, t in sorted(targets.TARGETS.items())
                    if t[3] == "wave51" and not (RV32 / "mesh_board_cases" / f"{n}.json").is_file()
                    and not (RV32 / "mesh_ret_cases" / f"{n}.json").is_file())
        try:  # the oracle needs unicorn; case_search.py loads verify.py the same way
            import importlib.util
            spec = importlib.util.spec_from_file_location("rv32_verify", RV32 / "verify.py")
            V = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(V)
            shared = V.shared
        except ImportError as exc:  # pragma: no cover
            self.skipTest(f"oracle not importable here: {exc}")
        try:  # building the case list reads the pinned ESP-IDF archives (absent on hermetic tier-1 runners)
            with_hook = list(targets.cases(name, shared.ARENA, V.NVS, V.IC, V.case))
        except FileNotFoundError as exc:
            self.skipTest(f"pinned ESP-IDF archive not present here: {exc.filename}")
        with mock.patch.object(targets, "mesh_board_cases", lambda name, base: iter(())), \
                mock.patch.object(targets, "mesh_ret_cases", lambda name, base: iter(())):
            without = list(targets.cases(name, shared.ARENA, V.NVS, V.IC, V.case))
        self.assertTrue(with_hook)
        self.assertEqual([(a, bytes(m)) for a, m in with_hook], [(a, bytes(m)) for a, m in without])


if __name__ == "__main__":
    unittest.main()
