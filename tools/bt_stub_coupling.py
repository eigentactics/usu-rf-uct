#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""BT domain screen (i), input: which stub callees may take an in-domain twin (bt-audit).

A twin replays a labelled case with its out-of-set stub results replaced by real ones. That is a real
callee outcome only when the callee has no side effect coupled to its result: the libmesh twin rule
(coordinator 2026-12-19), checked with tools/mesh_stub_coupling.py --args-only over the pinned
libbtdm_app.a members. A callee is twinnable when that tool scanned its function (a .text.NAME
section) and found it uncoupled. A function in an .iram1.N section, or one the archive does not
define, is not scanned and is never twinnable. The per-run call count rule (more than one call in a
run: no twin) is applied from btdm_stub_callers.json by targets.py.

    . $IDF_PATH/export.sh
    python3 -B tools/bt_stub_coupling.py --out oracle/rv32/btdm_stub_coupling.json
"""
import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    returns = json.loads((ROOT / "oracle/rv32/btdm_stub_returns.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        members = Path(tmp) / "m"
        members.mkdir()
        subprocess.run(["riscv32-esp-elf-ar", "x", str(Path(os.environ["IDF_PATH"]) / ARCHIVE)], cwd=members, check=True)
        empty = Path(tmp) / "callers.json"
        empty.write_text("{}")
        coupled_out = Path(tmp) / "coupled.json"
        subprocess.run(["python3", "-B", str(ROOT / "tools/mesh_stub_coupling.py"), str(members), str(empty),
                        str(coupled_out), "--args-only"], check=True, stdout=subprocess.DEVNULL)
        coupled = set(json.loads(coupled_out.read_text())["coupled"])
        scanned = set()
        for obj in members.glob("*.o"):
            text = subprocess.run(["riscv32-esp-elf-objdump", "-h", str(obj)], capture_output=True, text=True).stdout
            scanned |= set(re.findall(r"\s\.text\.(\S+)\s", text))
    twinnable = sorted(cb for cb in returns["exact"]
                       if returns["function"].get(cb, cb) in scanned and returns["function"].get(cb, cb) not in coupled)
    a.out.write_text(json.dumps({"about": __doc__.strip().splitlines()[0], "twinnable": twinnable}, indent=1) + "\n")
    print(len(returns["exact"]), "exact-set callees;", len(twinnable), "twinnable")


if __name__ == "__main__":
    main()
