#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per screened libphy body: how many fixture cases screen (ii) labels, and a digest over their case digests.

Runs targets.cases (the labelled stream the verifier grades) for every body with a screen row in
oracle/rv32/phy_caller_args.json. `arg_labelled` counts the cases labelled by screen (ii) ("match no
default-build call site"), `digest` is sha256 over their targets.case_digest values in order (so a reader
with the same pools can check the exact set), `twins` the cases the screen added. Needs the case pools
(oracle/regenerate-cases.py) and unicorn.

    uv run -q --no-project --with pyelftools==0.33 --with unicorn==2.1.4 python -B labels.py --out labels.json
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "oracle/rv32"))
sys.path.insert(0, str(ROOT / "tools/leaf-campaign"))
import verify as shared  # noqa: E402
from cases import case, IC, NVS  # noqa: E402
import targets  # noqa: E402
import domain_label  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    table = json.loads((ROOT / "oracle/rv32/phy_caller_args.json").read_text())["bodies"]
    out = {}
    for name in sorted(k for k, v in table.items() if v.get("screen") and not v["unconstrained"]):
        total = argl = twins = 0
        h = hashlib.sha256()
        for args_, mem in targets.cases(name, shared.ARENA, NVS, IC, case):
            total += 1
            why = domain_label.reason_of(mem) or ""
            if "default-build call site" in why:
                argl += 1
                h.update(targets.case_digest(args_, mem).encode())
        with_off = mock_rows(name)
        base = sum(1 for _ in with_off)
        out[name] = {"cases": total, "arg_labelled": argl, "added": total - base, "digest": h.hexdigest()}
        print(name, out[name], flush=True)
    Path(args.out).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")


def mock_rows(name):
    """The same stream with the body's screen row removed (the control: nothing labelled by screen (ii))."""
    saved = targets._PHY_ARGS
    rows = dict(saved or json.loads((ROOT / "oracle/rv32/phy_caller_args.json").read_text())["bodies"])
    rows.pop(name, None)
    targets._PHY_ARGS = rows
    try:
        return list(targets.cases(name, shared.ARENA, NVS, IC, case))
    finally:
        targets._PHY_ARGS = saved


if __name__ == "__main__":
    main()
