#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: the dependency manifests agree with each other and with the scripts' PEP 723 pins."""
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
QUOTED = re.compile(r""""([^"]*)"|'([^']*)'""")


def requirement_lines(name):
    return {l.split("#")[0].strip() for l in (REPO / name).read_text().splitlines() if l.split("#")[0].strip()}


def pyproject_lists():
    """[project] dependencies and [project.optional-dependencies] bench (stdlib-only: 3.10 has no tomllib)."""
    text = (REPO / "pyproject.toml").read_text()
    def array(key):
        m = re.search(rf"(?ms)^{key} = \[(.*?)^\]", text)
        return {(a or b).strip() for a, b in QUOTED.findall(m.group(1))}
    return array("dependencies"), array("bench"), re.search(r'requires-python = "([^"]+)"', text).group(1)


def norm(req):
    return re.sub(r"\s+", "", req.replace("'", '"'))


class Pins(unittest.TestCase):
    def test_pyproject_matches_requirements(self):
        core, bench, _ = pyproject_lists()
        self.assertEqual({norm(r) for r in core}, {norm(r) for r in requirement_lines("requirements.txt")})
        self.assertEqual({norm(r) for r in bench}, {norm(r) for r in requirement_lines("requirements-optional.txt")})
        for r in core | bench:
            self.assertRegex(r, r"^[A-Za-z0-9_.-]+==[0-9][0-9.]*( ;.*)?$", "every dependency is pinned exactly")

    def test_running_python_is_in_the_supported_range(self):
        _, _, spec = pyproject_lists()
        a, b, c, d = map(int, re.fullmatch(r">=(\d+)\.(\d+),<(\d+)\.(\d+)", spec).groups())
        self.assertGreaterEqual(sys.version_info[:2], (a, b))
        self.assertLess(sys.version_info[:2], (c, d))

    def test_pep723_script_pins_agree(self):
        core = {r.split("==")[0]: r.split("==")[1] for r in requirement_lines("requirements.txt")}
        # Seven older scripts still pin pyelftools 0.32; their bytes are part of verifier
        # fingerprints, so they are left as graded. Any other pin must match requirements.txt.
        allowed = {package: {version} for package, version in core.items()}
        allowed["pyelftools"].add("0.32")
        seen = 0
        for path in list(REPO.glob("tools/**/*.py")) + list(REPO.glob("oracle/**/*.py")) + list(REPO.glob("bench/**/*.py")):
            if path.is_symlink() or any(p.is_symlink() for p in path.parents if REPO in p.parents):
                continue
            head = path.read_text(errors="replace")[:3000]
            m = re.search(r"(?m)^# /// script\n(.*?)^# ///", head, re.S)
            if not m:
                continue
            for pkg, ver in re.findall(r'"([A-Za-z0-9_.-]+)==([0-9.]+)"', m.group(1)):
                seen += 1
                self.assertIn(pkg, allowed, f"{path.relative_to(REPO)} pins {pkg}, which is not in requirements.txt")
                self.assertIn(ver, allowed[pkg], f"{path.relative_to(REPO)} pins {pkg}=={ver}")
        self.assertGreater(seen, 20)


if __name__ == "__main__":
    unittest.main()
