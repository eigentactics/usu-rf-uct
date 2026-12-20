# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The libmesh chain harness's mutation suite (tools/mesh_chain_mutants.py).

Tier 1 (TestAnchors): every mutant's anchor occurs exactly once in oracle/rv32/mesh_chain.py.
Tier 2 (TestKilled, needs uv and ESP-IDF, as the Smoke tests do): each mutant is applied to a copy of
the harness, test_mesh_chain and test_mesh_chain_models run there, and they must fail. The bar is
every mutant killed (coordinator ruling after review 42).
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "oracle/rv32/mesh_chain.py"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh_chain_mutants import CONTROLS, MUTANTS  # noqa: E402


class TestAnchors(unittest.TestCase):
    def test_ids_are_unique(self):
        self.assertEqual(len({m[0] for m in MUTANTS + CONTROLS}), len(MUTANTS + CONTROLS))

    def test_every_anchor_occurs_once(self):
        text = SOURCE.read_text()
        for mid, _, _, find, repl in MUTANTS + CONTROLS:
            with self.subTest(mutant=mid):
                self.assertEqual(text.count(find), 1)
                self.assertNotEqual(find, repl)


TIMED_OUT = -1


def control_failures(results):
    """RESULTS: [(id, target, returncode)] of the retail-correct controls. A control fails the suite when its
    run fails or times out (coordinator, review 48 follow-up): a timeout is never a pass, and for a control
    never counted as a kill either."""
    return [f"{mid} ({target})" + (": timed out" if rc == TIMED_OUT else "") for mid, target, rc in results if rc != 0]


class ControlTimeouts(unittest.TestCase):
    def test_a_timed_out_control_fails_the_suite(self):
        self.assertEqual(control_failures([("C1", "a", 0), ("C2", "b", TIMED_OUT), ("N21", "c", 1)]),
                         ["C2 (b): timed out", "N21 (c)"])


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH") and shutil.which("riscv32-esp-elf-gcc"),
                     "needs uv and ESP-IDF (tier 2)")
class TestKilled(unittest.TestCase):
    def run_tests(self, tree):
        env = dict(os.environ, MESH_CHAIN_MUTATION_RUN="1")      # skips the slow reason sweep
        # a kill counts only when a test outside NegativeControls fails (review 48): NegativeControls checks the
        # mutation anchors of the fact tests, so a mutant overlapping one would otherwise look killed
        # a run that hangs past the timeout counts as failing (returncode -1): the mutant changed behaviour
        try:
            return subprocess.run([sys.executable, "-B", "-m", "unittest", "test_mesh_chain",
                                   "test_mesh_chain_models.Facts", "test_mesh_chain_models.RetailDerived"],
                                  cwd=tree / "tools", capture_output=True, text=True, timeout=900, env=env)
        except subprocess.TimeoutExpired:
            return subprocess.CompletedProcess([], TIMED_OUT, "", "timed out")

    def tree(self, d, text):
        t = Path(d)
        (t / "oracle/rv32").mkdir(parents=True)
        (t / "tools").mkdir()
        (t / "oracle/rv32/mesh_chain.py").write_text(text)
        shutil.copy(ROOT / "oracle/rv32/mesh_disconnect_reasons.json", t / "oracle/rv32/")
        for f in ("test_mesh_chain.py", "test_mesh_chain_models.py", "syspath_guard.py"):
            shutil.copy(ROOT / "tools" / f, t / "tools" / f)
        (t / "tools/rv32-capacity").symlink_to("../oracle/rv32")
        return t

    def test_unmutated_copy_passes(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.run_tests(self.tree(d, SOURCE.read_text()))
            self.assertEqual(p.returncode, 0, p.stderr[-3000:])

    def test_every_mutant_is_killed(self):
        text = SOURCE.read_text()
        survivors = []
        for mid, _, target, find, repl in MUTANTS:
            with tempfile.TemporaryDirectory() as d:
                p = self.run_tests(self.tree(d, text.replace(find, repl)))
                if p.returncode == 0:
                    survivors.append(f"{mid} ({target})")
        self.assertEqual(survivors, [])

    def test_retail_correct_controls_survive(self):
        text = SOURCE.read_text()
        results = []
        for mid, _, target, find, repl in CONTROLS:
            with tempfile.TemporaryDirectory() as d:
                results.append((mid, target, self.run_tests(self.tree(d, text.replace(find, repl))).returncode))
        self.assertEqual(control_failures(results), [])


if __name__ == "__main__":
    unittest.main()
