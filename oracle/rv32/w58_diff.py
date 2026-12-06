#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Show retail vs candidate observations for wave58 cases (first mismatch, or --case N).

    uv run ... python -B oracle/rv32/w58_diff.py NAME [--case N]
"""
import argparse
import importlib.util
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_spec = importlib.util.spec_from_file_location("rv32verify", HERE / "verify.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
shared = V.shared
from targets import cases  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("--case", type=int)
a = ap.parse_args()
src = HERE.parent.parent / "targets/esp32c3/baseline/main/rate_helpers" / f"{a.name}.c"
with tempfile.TemporaryDirectory() as w:
    code, err = V.build(Path(w), a.name, src)
    if code:
        sys.exit(err)
    r = V.Machine(Path(w) / "retail.elf", a.name)
    c = V.Machine(Path(w) / "candidate.elf", a.name)
    for i, (args, mem) in enumerate(cases(a.name, shared.ARENA, V.NVS, V.IC, V.case)):
        if a.case is not None and i != a.case:
            continue
        out = []
        for m in (r, c):
            try:
                out.append(m.run(args, mem, i))
            except Exception as exc:  # noqa: BLE001
                out.append(("EXC", str(exc)))
        if a.case is None and out[0] == out[1]:
            continue
        print("case", i, "args", [hex(x) for x in args])
        for label, o in zip(("retail", "cand"), out):
            if o[0] == "EXC":
                print(label, o)
                continue
            print(label, "ret", None if o[0] is None else hex(o[0]))
            for call in o[2]:
                print("   ", call if not isinstance(call, tuple) else tuple(hex(x) if isinstance(x, int) else x for x in call))
        if out[0][0] != "EXC" and out[1][0] != "EXC":
            d = [k for k in range(len(out[0][1])) if out[0][1][k] != out[1][1][k]]
            print("mem diffs", [hex(shared.ARENA + k if k < shared.ARENA_BYTES else 0x410000 + k - shared.ARENA_BYTES) for k in d[:20]])
        break
