#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Data cases for one-way libmesh memcmp arms (c3-snowball-08; coordinator ruling: memcmp over in-domain
data is in domain, both outcomes).

memcmp is not a fixture stub: it compares case memory. For a target (body, site, missing outcome, call
offset of the memcmp whose result the site tests), this runs a generic base case with a hook on memcmp's
entry, records (a0, a1, a2) of that call (matched by its return address), and, when one operand lies in
the case arena, builds a case whose arena bytes there equal the other operand's bytes at that moment
(for an "equal" arm) or differ in one byte (for an "unequal" arm). The case is kept only if retail
reaches the missing outcome, returns cleanly, and the start case alone does not reach it.

    uv run --script tools/mesh_memcmp_search.py TARGETS.json OUT.json [--write]
TARGETS.json: [{"body", "site", "missing", "call": "0x.."  (auipc offset of the memcmp call),
                "want": "equal" | "unequal"}]
--write appends kept cases (generic base + arena diff) to oracle/rv32/mesh_ret_cases/<body>.json.
"""
import argparse, json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RV32 = ROOT / "oracle/rv32"
sys.path.insert(0, str(RV32))
GENERIC = 12


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets"); ap.add_argument("out"); ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    import case_search as CS
    from elftools.elf.elffile import ELFFile
    uc = CS.uc
    targets = json.loads(Path(args.targets).read_text())
    report = []
    for t in targets:
        body, site, missing, call = t["body"], int(t["site"], 16), int(t["missing"], 16), int(t["call"], 16)
        cfg = CS.config_for(body)
        with tempfile.TemporaryDirectory() as work:
            code, err = CS.V.build(Path(work), body, None)
            if code:
                report.append(dict(t, result=f"build failed: {err}")); continue
            elf = Path(work) / "retail.elf"
            with open(elf, "rb") as f:
                sym = ELFFile(f).get_section_by_name(".symtab")
                memcmp_addr = next((s["st_value"] for s in sym.iter_symbols() if s.name == "memcmp"), None)
            if memcmp_addr is None:
                report.append(dict(t, result="memcmp not in the fixture image")); continue
            s = CS.Searcher(elf, body, cfg)
            seen = []
            want_ra = s.m.entry + call + 8

            def hook(cpu, address, size, _):
                rv = CS.rv
                if cpu.reg_read(rv.UC_RISCV_REG_RA) == want_ra:
                    a0, a1, a2 = (cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(3))
                    seen.append((a0, a1, a2, bytes(cpu.mem_read(a0, a2)), bytes(cpu.mem_read(a1, a2))))
            s.m.cpu.hook_add(uc.UC_HOOK_CODE, hook, begin=memcmp_addr, end=memcmp_addr)
            base = cfg.base_cases(body)[:GENERIC]
            found = None
            for b, (bargs, bmem) in enumerate(base):
                seen.clear(); s.m.edges = {pc: set() for pc in s.m.edges}
                if s.try_case(tuple(bargs), bmem, b) is None or not seen:
                    continue
                plain = {(pc - s.m.entry, n - s.m.entry) for pc, e in s.m.edges.items() for n in e}
                if (site, missing) in plain:
                    continue
                a0, a1, n, d0, d1 = seen[0]
                for dst, src_bytes in ((a0, d1), (a1, d0)):
                    off = dst - CS.ARENA
                    if not (0 <= off and off + n <= CS.ARENA_BYTES):
                        continue
                    data = bytearray(src_bytes)
                    if t["want"] == "unequal":
                        data[0] ^= 0x01
                    mem = bytearray(bmem); mem[off:off + n] = data
                    seen.clear(); s.m.edges = {pc: set() for pc in s.m.edges}
                    if s.try_case(tuple(bargs), bytes(mem), b) is None:
                        continue
                    got = {(pc - s.m.entry, x - s.m.entry) for pc, e in s.m.edges.items() for x in e}
                    if (site, missing) in got:
                        # Store only the bytes that differ from the base case (same case memory, short diff).
                        found = dict(base=b, args=list(bargs), diff=CS.diff(bytes(bmem), bytes(mem)), operand=hex(off))
                        break
                if found:
                    break
            if not found:
                report.append(dict(t, result="not reached")); continue
            report.append(dict(t, result="reached", **{k: v for k, v in found.items() if k != "diff"}))
            if args.write:
                path = RV32 / "mesh_ret_cases" / f"{body}.json"
                path.parent.mkdir(exist_ok=True)
                d = json.loads(path.read_text()) if path.is_file() else {
                    "function": body, "family": "mesh-ret", "generator": "tools/mesh_memcmp_search.py", "cases": []}
                d["cases"].append({"base": found["base"], "args": found["args"], "diff": found["diff"],
                                   "generator": "mesh_memcmp_search.py (c3-snowball-08)",
                                   "credited": f"{t['site']}->{t['missing']}",
                                   "domain": f"memcmp at +{t['call']} over case data made {t['want']} "
                                             "(memcmp over in-domain data, coordinator ruling 2026-12-18)"})
                path.write_text(json.dumps(d, indent=1) + "\n")
    Path(args.out).write_text(json.dumps(report, indent=1) + "\n")
    for r in report:
        print(r["body"], r["site"], r["result"], r.get("operand", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
