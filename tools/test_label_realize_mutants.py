# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The label-realization mutation suite (tools/label_realize_mutants.py; review 47 R-H).

Tier 1 (TestAnchors): every mutant's anchor occurs exactly once in its file.
Tier 2 (TestKilled, needs uv and ESP-IDF): each mutant is applied to a hard-linked copy of the tree (the
mutated file is unlinked before it is written, so the tree itself is never touched) and the label suites run
there without their NegativeControls classes and the body-grading ones (which need the full tree). A mutant is killed when one fails or the run times out; every
mutant must be killed.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from label_realize_mutants import MUTANTS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCRATCH = ROOT / "local" / "lrmut"           # the mutated trees (never copied into one another)
SUITES = ["test_label_realize", "test_w5x_stub_domain", "test_image_load"]
RUNNER = """
import sys, unittest
sys.path.insert(0, ".")
loader, suite = unittest.TestLoader(), unittest.TestSuite()
for name in sys.argv[1:]:
    for group in loader.loadTestsFromName(name):
        for case in (group if isinstance(group, unittest.TestSuite) else [group]):
            cls = type(case).__name__
            if cls in ("NegativeControls", "CandidateMutantsFail", "Integration"):
                continue
            suite.addTest(case)
sys.exit(0 if unittest.TextTestRunner(verbosity=0).run(suite).wasSuccessful() else 1)
"""


class TestAnchors(unittest.TestCase):
    def test_each_anchor_is_unique(self):
        for mid, path, _, find, repl in MUTANTS:
            with self.subTest(mutant=mid):
                self.assertEqual((ROOT / path).read_text().count(find), 1)
                self.assertNotEqual(find, repl)


def linked_tree(dest):
    """A hard-linked copy of the working tree (without .git and local/, where SCRATCH is) at DEST."""
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = Path(dirpath).relative_to(ROOT)
        if rel == Path("."):
            dirnames[:] = [d for d in dirnames if d not in (".git", "local")]
        (dest / rel).mkdir(parents=True, exist_ok=True)
        for d in [d for d in dirnames if Path(dirpath, d).is_symlink()]:
            (dest / rel / d).symlink_to(os.readlink(Path(dirpath, d)))      # os.walk lists these as directories
            dirnames.remove(d)
        for f in filenames:
            src = Path(dirpath, f)
            if src.is_symlink():
                (dest / rel / f).symlink_to(os.readlink(src))
            else:
                os.link(src, dest / rel / f)


def mutate(tree, path, find, repl):
    target = tree / path
    text = target.read_text()
    original = (ROOT / path).stat().st_ino
    target.unlink()                              # break the hard link first: never write through it
    target.write_text(text.replace(find, repl))
    assert target.stat().st_ino != original and (ROOT / path).read_text() == text


def run_suites(tree):
    """(return code, output tail); -1 when the run times out."""
    try:
        p = subprocess.run([sys.executable, "-B", "-c", RUNNER] + SUITES,
                           cwd=tree / "tools", capture_output=True, text=True, timeout=1800)
        return p.returncode, (p.stdout + p.stderr)[-4000:]
    except subprocess.TimeoutExpired:
        return -1, "timed out"


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH"), "needs uv and ESP-IDF (tier 2)")
class TestKilled(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        SCRATCH.mkdir(parents=True, exist_ok=True)

    def test_unmutated_copy_passes(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as d:
            tree = Path(d, "t")
            linked_tree(tree)
            rc, out = run_suites(tree)
            self.assertEqual(rc, 0, out)

    def test_every_mutant_is_killed(self):
        survivors = []
        for mid, path, desc, find, repl in MUTANTS:
            with tempfile.TemporaryDirectory(dir=SCRATCH) as d:
                tree = Path(d, "t")
                linked_tree(tree)
                mutate(tree, path, find, repl)
                if run_suites(tree)[0] == 0:
                    survivors.append(f"{mid} ({desc})")
        self.assertEqual(survivors, [])


if __name__ == "__main__":
    unittest.main()
