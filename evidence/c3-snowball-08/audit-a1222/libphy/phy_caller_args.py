#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Audit A-1222, libphy: which libphy bodies get constant-only arguments from every default-build caller.

tools/mesh_caller_args.py's per-call-site constant analysis (tools/retail_arity.py flow engine), run for
libphy.a bodies over the Wi-Fi, PHY and BT-controller archives. Call sites in librftest.a and
libbttestmode.a are reported apart: ESP-IDF links them only with CONFIG_ESP_PHY_ENABLE_CERT_TEST
(default n). A body is unconstrained when it is public, named in ESP-IDF C source, address-taken or has
no default-build caller (as in mesh_caller_args.py). For the rest, each argument register whose value is
a constant at every default-build call site is listed with its constants: a case passing anything else
is outside the default domain (the set_rx_sense pattern, where the caller clamps rather than passes a
constant, needs a hand argument; see README.md).

    . $IDF_PATH/export.sh
    python3 -B phy_caller_args.py --out OUT.json
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools"))
import retail_arity as ra  # noqa: E402
import mesh_caller_args as mca  # noqa: E402

LIBDIRS = mca.LIBDIRS + ["components/bt/controller/lib_esp32c3_family/esp32c3"]
NON_DEFAULT = {"librftest.a", "libbttestmode.a"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    idf = os.environ.get("IDF_PATH") or sys.exit("IDF_PATH is not set (source export.sh)")
    archives = sorted(p for d in LIBDIRS for p in Path(idf, d).glob("*.a"))
    funcs, addr = [], set()
    for a in archives:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["riscv32-esp-elf-ar", "x", str(a)], cwd=d, check=True)
            for obj in sorted(Path(d).glob("*.o")):
                dis = subprocess.run(["riscv32-esp-elf-objdump", "-dr", str(obj)], capture_output=True, text=True, check=True).stdout
                rel = subprocess.run(["riscv32-esp-elf-objdump", "-r", str(obj)], capture_output=True, text=True, check=True).stdout
                sym = subprocess.run(["riscv32-esp-elf-readelf", "-sW", "-SW", str(obj)], capture_output=True, text=True, check=True).stdout
                tables = ra.jump_tables(rel, sym)
                fs = ra.parse(dis, obj.name)
                labels = {lb for f in fs for lb in f.labels}
                for f in fs:
                    f.jump_tables, f.text_labels, f.archive = tables, labels, a.name
                funcs += fs
                if a.name not in NON_DEFAULT:
                    addr |= ra.address_refs(dis) | ra.address_refs(rel)
    bodies = {f.name for f in funcs if f.archive == "libphy.a" and f.section.startswith(".text")}
    public = mca.public_names(idf) & bodies
    source = mca.idf_source_names(idf, bodies)
    sites = {b: [] for b in bodies}
    for f in funcs:
        for callee, off, regs in mca.call_site_args(f, bodies):
            sites[callee].append({"caller": f.name, "archive": f.archive, "offset": off, "a": regs})
    out = {}
    for b in sorted(bodies):
        default = [s for s in sites[b] if s["archive"] not in NON_DEFAULT]
        why = [w for w, hit in (("public", b in public), ("idf_source", b in source),
                                ("address_taken", b in addr), ("no_default_caller", not default)) if hit]
        const = {}
        if not why:
            for r in range(8):
                vals = [s["a"][r] for s in default]
                if all(v is not None and "addr" not in v for v in vals):
                    const[f"a{r}"] = sorted({x for v in vals for x in v})
        out[b] = {"unconstrained": why, "constant_args": const,
                  "sites": sorted(sites[b], key=lambda s: (s["archive"], s["caller"], s["offset"]))}
    Path(args.out).write_text(json.dumps(out, indent=0, sort_keys=True) + "\n")
    print(f"phy_caller_args: {len(out)} libphy bodies; {sum(1 for v in out.values() if v['unconstrained'])} unconstrained; "
          f"{sum(1 for v in out.values() if v['constant_args'])} with constant-only arguments")


if __name__ == "__main__":
    main()
