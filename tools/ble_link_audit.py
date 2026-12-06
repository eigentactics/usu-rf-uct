#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Count the BT controller ledger bodies a BLE workload image links, and who owns them.

link_owners.py keys ledger entries by bare symbol, so it cannot see the flash-only
controller's entries ("btdm_flash::<symbol>"). This picks the controller archive the
build actually used (CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY in its sdkconfig), resolves each
ledger entry of that archive against the ELF, and reports per entry whether the linked
body came from the C (libmain) or a retail archive. It also lists the linked objects that
reference the ROM controller's function-table pointers (r_modules_funcs_p, r_ip_funcs_p,
r_plf_funcs_p): the retail flash-only controller references none of them.

    python3 -B tools/ble_link_audit.py local/ble-check/removed-flash [--json OUT]
"""
import argparse
import collections
import json
from pathlib import Path
import re
import subprocess

from link_owners import ROOT, map_ranges, owner, tool

ROM_TABLES = ("r_modules_funcs_p", "r_ip_funcs_p", "r_plf_funcs_p")


def cross_references(map_text, symbols):
    """{symbol: [referencing input objects]} from the linker map's cross-reference table."""
    table = map_text.split("Cross Reference Table\n", 1)[1] if "Cross Reference Table\n" in map_text else ""
    refs, current = {}, None
    for line in table.splitlines():
        if line and not line.startswith(" "):
            name, _, rest = line.partition(" ")
            current = name if name in symbols else None
            if current:
                refs[current] = [rest.strip()] if rest.strip() else []
        elif current and line.strip():
            refs[current].append(line.strip())
    return refs


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    sdkconfig = (args.build / "sdkconfig").read_text()
    flash_only = re.search(r"(?m)^CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=y$", sdkconfig) is not None
    archive = "libbtdm_app_flash.a" if flash_only else "libbtdm_app.a"
    elf = args.build / "c3_diagnostic.elf"
    map_text = (args.build / "c3_diagnostic.map").read_text()
    ranges = map_ranges(map_text)
    starts = [r[0] for r in ranges]
    symbols = {}
    for line in subprocess.check_output([tool("nm"), "--defined-only", str(elf)], text=True).splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in "TtWw":
            symbols.setdefault(parts[2], int(parts[0], 16))
    entries = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    mine = {key: e for key, e in entries.items() if Path(e.get("archive", "")).name == archive}
    linked, retail, unknown, risky = [], [], [], []
    coverage = collections.Counter()
    for key, entry in mine.items():
        name = key.split("::", 1)[-1]
        if name not in symbols:
            continue
        source = owner(ranges, starts, symbols[name])
        if source is None:
            unknown.append(name)
        elif "libmain.a(" in source:
            linked.append(name)
            coverage[entry.get("coverage")] += 1
            if "integration_risk" in entry:
                risky.append(name)
        else:
            retail.append((name, source))
    refs = cross_references(map_text, set(ROM_TABLES))
    table_refs = {}
    for table in ROM_TABLES:
        objects = refs.get(table, [])
        table_refs[table] = {
            "objects": len(objects),
            "libmain_objects": sum("libmain.a(" in o for o in objects),
            "retail_objects": sorted(o for o in objects if "libmain.a(" not in o),
        }
    report = {
        "build": str(args.build),
        "flash_only": flash_only,
        "archive": archive,
        "ledger_entries": len(mine),
        "linked_from_c": len(linked),
        "linked_from_c_by_coverage": dict(coverage),
        "linked_with_integration_risk": len(risky),
        "linked_from_retail": len(retail),
        "owner_unknown": unknown,
        "retail_owned": retail,
        "rom_table_references": table_refs,
        "linked_from_c_symbols": sorted(linked),
    }
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    print(f"{args.build}: {archive} ({'flash-only' if flash_only else 'ROM+IRAM'}); "
          f"{len(linked)} ledger bodies linked from C, {len(retail)} from retail, "
          f"{len(unknown)} owner unknown; {len(risky)} linked C bodies carry integration_risk")
    for table, info in table_refs.items():
        print(f"  {table}: referenced by {info['objects']} objects ({info['libmain_objects']} C)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
