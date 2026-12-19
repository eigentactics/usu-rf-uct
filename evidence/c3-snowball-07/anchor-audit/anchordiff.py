#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""What a symbol-name scan misses: anchor-only stores, bulk writes and escapes per symbol.

    python3 anchordiff.py SYMBOL ... --nvsscan NVSSCAN.py [--json OUT] --archives A.a ...

(`--archives` takes every following argument, so put it last.)

Section anchors (`.LANCHORn`, the section symbol) are local to the member that defines the object,
so every reference a symbol-name scan can miss lies in that member. For each SYMBOL this script:
1. finds its definition and section aliases with anchorrefs.py;
2. runs review 29's nvsscan.py (its `LO, HI` set to 0 and the object's size) over the defining
   member twice: aliasing only SYMBOL, as a symbol-only scan would, and aliasing SYMBOL plus every
   anchor alias;
3. prints the store, bulk, unknown-offset and escape lines that appear only in the second run.

An empty difference means the anchors hide nothing for that symbol: every claim about its writers
stands or falls on the symbol-name evidence alone. A non-empty difference lists the hidden
references; every claim about that symbol must be re-checked against them.
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("anchorrefs", HERE / "anchorrefs.py")
AR = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(AR)

KEEP = re.compile(r"^(HIT|BULK|BULK-UNK|UNK-STORE|ESC|ESCAPE|ARG|INDIRECT-JUMP|store|bulk)\t")


def nvs_lines(nvsscan_text, size, dis, aliases):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(re.sub(r"^LO, HI = .*$", f"LO, HI = 0, {size}", nvsscan_text, count=1, flags=re.M))
        tool = f.name
    try:
        cmd = ["python3", "-B", tool]
        for a in aliases:
            cmd += ["--alias", f"{a}=s_wifi_nvs"]
        out = subprocess.run(cmd + [dis, "--all"], capture_output=True, text=True, check=True).stdout
    finally:
        os.unlink(tool)
    # drop the trailing listing text (column 5); keep kind, function, address, detail
    return {"\t".join(line.split("\t")[:4]) for line in out.splitlines() if KEEP.match(line)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nvsscan", required=True)
    ap.add_argument("--archives", nargs="+", required=True)
    ap.add_argument("--json")
    ap.add_argument("names", nargs="+")
    a = ap.parse_args()
    nv = Path(a.nvsscan).read_text()
    assert re.search(r"^LO, HI = ", nv, re.M), "nvsscan.py without the LO, HI line"
    found = AR.scan(a.archives, set(a.names))
    report = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name in a.names:
            defs = found[name]["definitions"]
            if not defs:
                print(f"== {name}: no definition in these archives (ROM or not linked)")
                report[name] = {"definition": None}
                continue
            for d in defs:
                arch = next(x for x in a.archives if os.path.basename(x) == d["archive"])
                wd = os.path.join(tmp, f"{len(os.listdir(tmp)):02d}-{d['archive']}")
                os.makedirs(wd, exist_ok=True)
                subprocess.run(["riscv32-esp-elf-ar", "x", os.path.abspath(arch), d["member"]], cwd=wd, check=True)
                dis = os.path.join(wd, d["member"] + ".dis")
                with open(dis, "w") as f:
                    subprocess.run([AR.OBJDUMP, "-dr", "--no-show-raw-insn", os.path.join(wd, d["member"])],
                                   stdout=f, check=True)
                anchors = sorted({x["alias"] for x in found[name]["aliases"]
                                  if x["archive"] == d["archive"] and x["member"] == d["member"]})
                size = max(d["size"], 1)
                plain = nvs_lines(nv, size, dis, [name])
                full = nvs_lines(nv, size, dis, [name] + anchors)
                hidden = sorted(full - plain)
                print(f"== {name}: {d['archive']}:{d['member']} {d['section']} size {d['size']}; anchors {anchors}")
                print(f"   symbol-only lines {len(plain)}, with anchors {len(full)}, hidden {len(hidden)}")
                for h in hidden:
                    print("   HIDDEN " + h)
                report[name] = {"definition": d, "anchors": anchors, "plain": sorted(plain),
                                "with_anchors": sorted(full), "hidden": hidden}
    if a.json:
        with open(a.json, "w") as f:
            json.dump(report, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
