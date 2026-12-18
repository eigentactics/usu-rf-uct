# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""build.sh and hybrid.py turn targets/esp32c3/baseline/CMakeLists.txt into the wrapper project's
CMakeLists.txt by rewriting its ${CMAKE_CURRENT_LIST_DIR}-relative repository paths. The baseline sits
three levels below the repository, so both must rewrite ../../../ (they used to rewrite ../, which
left every include pointing outside the repository and the wrapper project failed to configure).
No ESP-IDF is needed: this runs build.sh's own sed line and hybrid.py's own replace calls."""
import re
import shlex
import subprocess
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BASELINE = ROOT / "targets/esp32c3/baseline/CMakeLists.txt"
REPO = "/REPO"


def build_sh_wrapper():
    line = next(l for l in (HERE / "build.sh").read_text().splitlines() if l.startswith("sed -e ") and "baseline/CMakeLists.txt" in l)
    args = shlex.split(line.split(" > ")[0].replace("$repo", REPO))
    args[-1] = str(BASELINE)
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def hybrid_wrapper():
    source = (HERE / "hybrid.py").read_text()
    text = BASELINE.read_text()
    pairs = re.findall(r"""\.replace\(['"](\$\{CMAKE_CURRENT_LIST_DIR\}[^'"]*?"?)['"], f['"]\{ROOT\}(/?"?)['"]\)""", source)
    assert pairs, "hybrid.py's replace calls not found"
    for old, new in pairs:
        text = text.replace(old, REPO + new)
    return text


class WrapperPaths(unittest.TestCase):
    def check(self, wrapper):
        self.assertNotRegex(wrapper, r"\$\{CMAKE_CURRENT_LIST_DIR\}/\.\.", "a repository-relative path was not rewritten")
        self.assertIn(f'set(C3_REPO_DIR "{REPO}")', wrapper)
        self.assertNotIn(f"{REPO}/..", wrapper)
        self.assertIn(f"{REPO}/tools/archive-out/archive_out.cmake", wrapper)

    def test_build_sh(self):
        self.check(build_sh_wrapper())

    def test_hybrid_matches_build_sh(self):
        self.check(hybrid_wrapper())
        self.assertEqual(hybrid_wrapper(), build_sh_wrapper())


if __name__ == "__main__":
    unittest.main()
