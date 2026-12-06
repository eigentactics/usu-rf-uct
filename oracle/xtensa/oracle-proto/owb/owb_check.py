#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""PS.OWB after window overflow, underflow and alloca: xtemu, xtemu without the OWB update (the old
behaviour, which must differ), and Unicorn when its build is available.  Compares OWB relative to
WindowBase (the absolute window position is the harness's choice).

Usage (from oracle-proto, ESP-IDF exported): python3 -B owb/owb_check.py [--engines xtemu,xtemu-old,unicorn]"""
import argparse, struct, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import xtemu, xtelf
from run_torture import call, STACK_LO, STACK_HI

OUT = 0x3FCB0000


class XtOld(xtemu.Xt):
    def _set_owb(self):
        pass


def engine(name):
    if name == "xtemu":
        return xtemu.Xt()
    if name == "xtemu-old":
        return XtOld()
    sys.path.insert(0, str(HERE.parent / "unicorn"))
    import ucxt
    ucxt.UcXt.Fault = xtemu.XtFault
    return ucxt.UcXt()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engines", default="xtemu,xtemu-old")
    args = ap.parse_args()
    elf_path = HERE / "owb_probe.elf"
    subprocess.run(["xtensa-esp32s3-elf-gcc", "-nostdlib", "-T", str(HERE.parent / "torture/link.ld"), "-Wl,-e,owb_over",
                    "-o", str(elf_path), str(HERE / "owb_probe.S")], check=True)
    elf = xtelf.Elf(elf_path)
    rows = {}
    for name in args.engines.split(","):
        got = []
        for probe in ("owb_over", "owb_under", "owb_alloca"):
            xt = engine(name)
            xt.mem_map(STACK_LO, STACK_HI - STACK_LO)
            xt.mem_map(OUT, 0x1000)
            elf.load(xt)
            call(xt, elf.symbols[probe][0], [OUT])
            w = struct.unpack("<8I", xt.mem_read(OUT, 32))
            pairs = {"owb_over": (0, 1), "owb_under": (2, 3), "owb_alloca": (4, 5)}[probe]
            ps, wb = w[pairs[0]], w[pairs[1]]
            got.append(((ps >> 8) - wb) & 15)        # OWB relative to the WindowBase at the read
        rows[name] = got
        print(f"{name:10} OWB - WindowBase after overflow, underflow, alloca: {got}")
    if "xtemu" in rows and "unicorn" in rows:
        print("xtemu == unicorn:", rows["xtemu"] == rows["unicorn"])
        if rows["xtemu"] != rows["unicorn"]:
            sys.exit(1)
    if "xtemu-old" in rows and "xtemu" in rows:
        print("old behaviour differs (negative control):", rows["xtemu-old"] != rows["xtemu"])
        if rows["xtemu-old"] == rows["xtemu"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
