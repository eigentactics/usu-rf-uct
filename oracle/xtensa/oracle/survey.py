#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-body survey of a pinned archive, smallest body first: what a fixture for it has to handle.

For every body: size, instruction count, conditional-branch sites, callees (direct by name, and
indirect through registers), literal references, argument registers read before written, whether
it uses FP/boolean instructions or special registers (the entry-state caveat of
../oracle-proto/special_reg_uses.py: ps, windowbase, windowstart, ccount, rsil), instructions
xtemu does not model, and the C3 counterpart from ../phy-map/phy_map.json where there is one.

Usage: survey.py [ARCHIVE] [--json FILE]      (default libcoexist.a)
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import json
from pathlib import Path

from . import catalog, insn, layout, objfile

PHY_MAP = layout.REPO / "targets" / "esp32s3" / "phy-map" / "phy_map.json"


def survey(archive):
    mapped = {}
    if PHY_MAP.is_file():
        mapped = json.loads(PHY_MAP.read_text())["archives"].get(archive, {}).get("symbols", {})
    rows = []
    for body in catalog.load()["bodies"]:
        if body["archive"] != archive:
            continue
        obj = catalog.members(archive)[body["member"]]
        section = obj.section(body["section"])
        code = catalog.instructions(body)
        names = [i.name for i in code]
        lo, hi = body["offset"], body["offset"] + body["size"]
        called, literals = [], []
        for reloc in obj.relocs(section):
            if reloc.type == objfile.R_XTENSA_ASM_EXPAND and lo <= reloc.offset < hi:
                called.append(reloc.symbol.name)
        # literals the body's l32r instructions load: (symbol + addend) from the pool's relocations
        pool = {r.offset: r for r in obj.relocs(section) if r.type == objfile.R_XTENSA_32}
        for i in code:
            if i.name == "l32r":
                reloc = pool.get(i.ops[1])
                if reloc is not None:
                    inplace = int.from_bytes(section.data[i.ops[1]:i.ops[1] + 4], "little")
                    literals.append(reloc.symbol.name + (f"+{inplace + reloc.addend:#x}" if inplace + reloc.addend else ""))
                else:
                    literals.append(f"{int.from_bytes(section.data[i.ops[1]:i.ops[1] + 4], 'little'):#x}")
        args, complete = catalog.args_read(body)
        sites = insn.sites(code)
        mnemonics = {name for name in names if name}
        special = sorted(name for name in mnemonics if name.split(".")[0] in ("rsr", "wsr", "xsr", "rur", "wur") or name == "rsil")
        c3 = mapped.get(body["names"][0], {})
        rows.append(dict(
            name=body["names"][0], member=body["member"], section=body["section"], offset=body["offset"], size=body["size"],
            named=body["named"], instructions=len(code), branch_sites=len(sites),
            calls=sum(name in insn.CALLS for name in names), named_calls=called,
            indirect_calls=sum(name in insn.CALLS for name in names) - len(called),
            literals=literals, args_read=[f"a{r}" for r in args], args_complete=complete,
            fp=insn.uses_fp(mnemonics), special_registers=special, entry_state=insn.caveats(mnemonics),
            unmodelled=sum(name is None for name in names), jump_tables=names.count("jx"),
            loops=sum(name in insn.LOOPS for name in names),
            c3_class=c3.get("cls"), c3_source=c3.get("c3_source")))
    rows.sort(key=lambda row: (row["size"], row["name"]))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("archive", nargs="?", default="libcoexist.a")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    rows = survey(args.archive)
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1) + "\n")
    print(f"{args.archive}: {len(rows)} bodies, {sum(row['size'] for row in rows)} bytes, "
          f"{sum(bool(row['fp']) for row in rows)} use FP, {sum(bool(row['entry_state']) for row in rows)} with entry-state caveats, "
          f"{sum(bool(row['special_registers']) for row in rows)} use special registers, "
          f"{sum(bool(row['unmodelled']) for row in rows)} with unmodelled instructions")
    for row in rows:
        print(f"{row['size']:5d} {row['instructions']:4d}i {row['branch_sites']:3d}b {len(row['named_calls']):2d}+{row['indirect_calls']}c "
              f"{','.join(row['args_read']) or '-':12s} {row['name']:44s} {row['member']:24s} {row['c3_class'] or '-':18s} "
              f"{' '.join(dict.fromkeys(row['literals']))[:90]}")


if __name__ == "__main__":
    main()
