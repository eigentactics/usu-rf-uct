#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Print targets.case_digest for case indices of a body's unlabelled case stream: the "sha256" an
oracle/rv32/domain_overrides.json entry needs (audit A-1222-full). Needs the body's generated pools.

    uv run --script tools/override_digest.py NAME [INDEX...]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "oracle/rv32"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "tools/leaf-campaign"))
from cases import case, IC, NVS  # noqa: E402
import targets as T  # noqa: E402


def main(argv):
    name, want = argv[0], {int(x) for x in argv[1:]}
    for i, (args, memory) in enumerate(T._cases_unlabelled(name, 0x400000, NVS, IC, case)):
        if not want or i in want:
            print(i, T.case_digest(args, memory), [hex(a & 0xFFFFFFFF) for a in args])


if __name__ == "__main__":
    main(sys.argv[1:])
