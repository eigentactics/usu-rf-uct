#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Search for extra libmesh fixture cases that reach unreached retail branch outcomes.

The wave50/wave51 libmesh fixture gives every body the same twelve generic cases,
so most retail conditional branches were reached one way only and were exempted
in verify.py's assert_hangs table. The search itself now lives in case_search.py
(archive-agnostic); this is its libmesh configuration (MeshConfig), with the
original command line and output (mesh_cases/<name>.json, generator
"mesh_cases.py"). With the same seed it makes the same cases as before.

Accepted cases are sparse byte diffs against one of the twelve base cases;
targets.py appends them after the base cases, in order, so the verifier replays
exactly the sequence searched here (callback state such as the malloc bump
pointer carries across cases). The retail body is the only oracle used to choose
cases; the candidate C only reports divergences.

  uv run --script oracle/rv32/mesh_cases.py NAME --source FILE.c [--iters N]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import case_search  # noqa: E402

OUT = HERE / "mesh_cases"


if __name__ == "__main__":
    case_search.main(cfg=case_search.MeshConfig(), out_default=OUT)
