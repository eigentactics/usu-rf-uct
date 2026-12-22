#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Pointer arguments of the screened libphy bodies: what callers pass and how the body uses it (debt census).

For every screened body (oracle/rv32/phy_caller_args.json) and every live register that some in-domain
tuple fixes to an address: the address identities the call sites pass ("stack" or the relocation's
symbol), and how the body's retail code uses the incoming pointer, by a forward scan of copies (mv/addi
of the entry register, may-analysis over tools/retail_arity.py's flow engine): `loads` (a load's base),
`stores` (a store's base), `passes` (an argument register at a call). A body that loads through the
pointer, or passes it to a callee, depends on fields whose in-domain values the screen does not check.
`field_screen`: "free (out-parameter only)" when the body only stores through it (ruling 2026-12-22),
else "needs field screen" (including a pointer with no visible use: spills are not followed).

    . $IDF_PATH/export.sh
    python3 -B ptr_fields.py --out ptr_fields.json
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import retail_arity as ra  # noqa: E402


def uses(fn, k):
    """How FN uses its incoming a<k>: {'loads', 'stores', 'passes'} subset."""
    init = {r: frozenset() for r in ra.AREGS}
    init[ra.AREGS[k]] = frozenset({True})
    out = set()

    def step(st, i, info, record):
        kind, rd, regs, base, callee, _ = info
        ins = fn.insns[i]
        if record:
            if base and st.get(base) and ins.op in ra.STORES:
                out.add("stores")
            elif base and st.get(base):
                out.add("loads")
            if kind in ("call", "tail", "icall", "itail") and any(st.get(a) for a in ra.AREGS):
                out.add("passes")
        st = dict(st)
        if kind in ("call", "icall"):
            for r in ra.CLOBBER:
                st[r] = frozenset()
            return st
        if rd and rd != "zero":
            copy = ins.op in ("mv", "addi") and regs and not ins.relocs and st.get(regs[0])
            st[rd] = frozenset({True}) if copy else frozenset()
        return st

    ra._flow(fn, init, step, fn.text_labels)
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    idf = os.environ.get("IDF_PATH") or sys.exit("IDF_PATH is not set")
    table = json.loads((ROOT / "oracle/rv32/phy_caller_args.json").read_text())["bodies"]
    funcs = {}
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["riscv32-esp-elf-ar", "x", str(Path(idf, "components/esp_phy/lib/esp32c3/libphy.a"))],
                       cwd=d, check=True)
        for obj in sorted(Path(d).glob("*.o")):
            dis = subprocess.run(["riscv32-esp-elf-objdump", "-dr", str(obj)], capture_output=True, text=True,
                                 check=True).stdout
            for f in ra.parse(dis, obj.name):
                f.jump_tables, f.text_labels = {}, set()
                funcs.setdefault(f.name, f)
    rows = {}
    for name, row in sorted(table.items()):
        if not row.get("screen"):
            continue
        regs = sorted({k for alt in row["screen"] for k, v in alt if v == "addr"})
        for k in regs:
            idents = sorted({str(t[k])[5:] for s in row["sites"] for t in s["tuples"] if str(t[k]).startswith("addr")})
            u = uses(funcs[name], k)
            # coordinator ruling 2026-12-22: out-parameter-only arguments are field-screen-free. Only a
            # pointer the body stores through and never loads through or passes on qualifies; no visible
            # use (a spill this scan does not follow) does not.
            status = "free (out-parameter only)" if u == ["stores"] else "needs field screen"
            rows.setdefault(name, {})[f"a{k}"] = {"passed": idents, "body_uses": u, "field_screen": status}
    Path(args.out).write_text(json.dumps(rows, indent=1, sort_keys=True) + "\n")
    dep = sorted(n for n, r in rows.items() if any({"loads", "passes"} & set(v["body_uses"]) for v in r.values()))
    free = sum(1 for r in rows.values() for v in r.values() if v["field_screen"].startswith("free"))
    total = sum(len(r) for r in rows.values())
    print(f"ptr_fields: {len(rows)} bodies with address arguments; {len(dep)} load through one or pass one on; "
          f"{free} of {total} address registers field-screen-free (out-parameter only)")


if __name__ == "__main__":
    main()
