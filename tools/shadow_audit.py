#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Compare who defines each global symbol in the retail and the reconstructed image.

Per-body grading links one body against fixture-provided data, so it never sees which object
the firmware link picks for a symbol. Two ways that choice differs from retail:

- C shadows ESP-IDF (fails): retail resolves a symbol to an ESP-IDF source object, and the
  reconstructed image resolves it to our C (libmain). A C definition, even a weak one, stops the
  linker from pulling the ESP-IDF archive member that retail's undefined references pulled.
  fixtures/ftm-fix-01: ieee80211_ftm_data.c's weak zero est_PHY_*_FTM_COMP words displaced
  esp_wifi's ftm_load_calibration.c, ftm_get_phy_comp() returned 0 and every FTM reading failed.
- ESP-IDF default instead of the C (reported): retail resolves a ledger body to a retail blob
  (which beat ESP-IDF's weak default), and the reconstructed image links ESP-IDF's weak default
  instead of the C replacement, because a weak definition already satisfied the reference before
  the linker reached the libmain member.

    python3 -B tools/shadow_audit.py RETAIL_BUILD SOURCE_BUILD [--json OUT]

Exit 1 when C shadows an ESP-IDF definition.
"""
import argparse
import bisect
import re
import json
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
owners = runpy.run_path(str(ROOT / "tools/link_owners.py"), run_name="shadow_audit")


def kind(source):
    if source is None:
        return "unknown"
    if owners["is_c"](source):
        return "c"
    if source.startswith("wifi-abi/") or "/lib/esp32c3/" in source or "/lib_esp32c3_family/" in source:
        return "blob"
    if "esp-idf/" in source or "/esp-idf/components/" in source:
        return "idf"
    return "other"


# Symbols the linker script assigns ("0x... __global_pointer$ = (. + 0x800)", "PROVIDE (sym = ...)") are
# not defined by any object; attributing them to the input section at their address names an
# arbitrary owner that changes with the layout (C3 reach: __global_pointer$ landed in trc_data.c.obj
# in a UART-console build). They are left out.
# The map prints PROVIDE lines whether or not they take effect, so a name is left out only when no
# input object defines it: an object's definition is a bare "0xADDR  name" line under its input
# section, with no "=" (fail-closed: an object-defined name that is also PROVIDEd stays audited).
LINKER_ASSIGNMENT = re.compile(r"^\s+0x[0-9a-f]+\s+(?:PROVIDE \()?([A-Za-z_.$][A-Za-z0-9_.$]*)\s+=", re.M)
OBJECT_DEFINITION = re.compile(r"^\s+0x[0-9a-f]+\s+([A-Za-z_.$][A-Za-z0-9_.$]*)\s*$", re.M)


def linker_assigned(map_text):
    return set(LINKER_ASSIGNMENT.findall(map_text)) - set(OBJECT_DEFINITION.findall(map_text))


def definitions(build):
    """{symbol: (nm type, owning object)} for the global definitions of a build's ELF, without the
    symbols the linker script assigns."""
    map_text = (build / "c3_diagnostic.map").read_text()
    ranges = owners["map_ranges"](map_text)
    assigned = linker_assigned(map_text)
    starts = [r[0] for r in ranges]
    table = {}
    for line in subprocess.check_output([owners["tool"]("nm"), "--defined-only", str(build / "c3_diagnostic.elf")],
                                        text=True).splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in "TDBRGSVWv" and parts[2] not in assigned:
            index = bisect.bisect_right(starts, int(parts[0], 16)) - 1
            source = None
            if index >= 0 and ranges[index][0] <= int(parts[0], 16) < ranges[index][1]:
                source = ranges[index][2]
            table.setdefault(parts[2], (parts[1], source))
    return table


def audit(retail, source, ledger_names):
    shadows, defaults = [], []
    for name, (kind_s, owner_s) in sorted(source.items()):
        if name not in retail:
            continue
        kind_r, owner_r = retail[name]
        if kind(owner_r) == "idf" and kind(owner_s) == "c":
            shadows.append({"symbol": name, "retail": owner_r, "source": owner_s, "source_nm": kind_s})
        elif name in ledger_names and kind(owner_r) == "blob" and kind(owner_s) == "idf":
            defaults.append({"symbol": name, "retail": owner_r, "source": owner_s, "source_nm": kind_s})
    return {"c_shadows_idf": shadows, "idf_default_not_c": defaults}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("retail", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    report = audit(definitions(args.retail), definitions(args.source), {k.split("::")[-1] for k in ledger})
    if args.json:
        args.json.write_text(json.dumps(report, indent=1) + "\n")
    for row in report["c_shadows_idf"]:
        print(f"  SHADOW  {row['symbol']}: retail {row['retail'].split('/')[-1]}, ours {row['source'].split('/')[-1]}")
    for row in report["idf_default_not_c"]:
        print(f"  DEFAULT {row['symbol']}: retail {row['retail'].split('/')[-1]}, ours {row['source'].split('/')[-1]}")
    print(f"shadow audit: {len(report['c_shadows_idf'])} C definition(s) displacing ESP-IDF's, "
          f"{len(report['idf_default_not_c'])} ledger body(ies) linked as ESP-IDF's default instead of the C")
    return 1 if report["c_shadows_idf"] else 0


if __name__ == "__main__":
    sys.exit(main())
