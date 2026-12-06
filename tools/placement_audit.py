#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Check that every linked ledger body runs from the memory retail runs it from (IRAM or flash).

The emulator fixtures grade a body's behaviour, not where it is linked. A C replacement of a
retail IRAM body that lands in flash behaves the same on the host but runs through the flash
cache on the board, and cannot run at all while the cache is disabled. The http-station A/B
found 91 such TX/RX bodies costing about 40% of TCP throughput (evidence/tx-bisect-01).

For each ledger body linked into BUILD's ELF, the expected memory follows from its retail
section and the build's sdkconfig, by the rules tools/gen-wifi-iram-lf.py takes from the
esp_wifi and esp_coex linker fragments; the address in the ELF gives the actual one. Bodies
resolved to ROM are counted, not checked. Run on a retail build it checks the rules themselves.

    python3 -B tools/placement_audit.py BUILD_DIR [--json OUT]
"""
import argparse
import collections
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
rules = runpy.run_path(str(ROOT / "tools/gen-wifi-iram-lf.py"), run_name="placement_rules")
owners = runpy.run_path(str(ROOT / "tools/link_owners.py"), run_name="placement_owners")
btdm_rules = runpy.run_path(str(ROOT / "tools/gen-btdm-iram-lf.py"), run_name="placement_btdm_rules")
# Which ledger families a build links (IRAM or flash-only controller, BLE mesh, its
# log-compressed build): the same rule graded_built_audit.py applies.
variants = runpy.run_path(str(ROOT / "tools/graded_built_audit.py"), run_name="placement_variants")
IRAM = (0x4037C000, 0x403E0000)
ROM = (0x40000000, 0x40060000)
FLASH = (0x42000000, 0x42800000)


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


def sdkconfig(build):
    values = {}
    for line in (build / "sdkconfig").read_text().splitlines():
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line[len("CONFIG_"):].split("=", 1)
            values[key] = value
    return values


def holds(condition, config):
    if condition == rules["ALWAYS"]:
        return True
    return any(config.get(term.strip()) == "y" for term in condition.split("||"))


def region(address):
    for name, (lo, hi) in (("iram", IRAM), ("rom", ROM), ("flash", FLASH)):
        if lo <= address < hi:
            return name
    return "other"


def rom_override_iram(build, bt=False):
    cache = (build / "CMakeCache.txt")
    text = cache.read_text() if cache.exists() else ""
    def on(var, default):
        found = [l.split("=", 1)[1] for l in text.splitlines() if l.startswith(var + ":")]
        return (found[0] if found else default).upper() in ("ON", "1", "TRUE", "YES", "Y")
    return on("C3_ROM_OVERRIDE", "OFF") and on("C3_ROM_OVERRIDE_IRAM", "ON") and (not bt or on("C3_ROM_OVERRIDE_BT", "OFF"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build", type=Path)
    parser.add_argument("--elf", default="c3_diagnostic.elf")
    parser.add_argument("--json", type=Path)
    parser.add_argument("--allow-misplaced", nargs="*", default=[],
                        help="ledger keys known to be misplaced (reported, but not a failure)")
    args = parser.parse_args()
    config = sdkconfig(args.build)
    # C3_ROM_OVERRIDE builds (tools/rom-override/) link the C of the bodies retail runs from
    # mask ROM; with C3_ROM_OVERRIDE_IRAM their objects belong in IRAM, as ROM is always executable.
    forced = rules["rom_objects"]() if rom_override_iram(args.build) else set()
    if rom_override_iram(args.build, bt=True):  # C3_ROM_OVERRIDE_BT: the controller's ROM-bound bodies too
        forced |= btdm_rules["rom_objects"]()
    variant = variants["sdkconfig_variant"]((args.build / "sdkconfig").read_text())
    symbols = {}
    for line in subprocess.check_output([tool("nm"), "--defined-only", str(args.build / args.elf)],
                                        text=True).splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in "TtWwA":
            symbols.setdefault(parts[2], int(parts[0], 16))
    entries = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    ranges = owners["map_ranges"]((args.build / args.elf.replace(".elf", ".map")).read_text())
    starts = [r[0] for r in ranges]
    counts = collections.Counter()
    wrong = []
    for key, entry in entries.items():
        # A flash-only controller build links libbtdm_app_flash.a (keys "btdm_flash::NAME"), not
        # libbtdm_app.a, whose IRAM sections would otherwise be expected of the same names.
        # Only those alternative archives are filtered: any other entry whose symbol is linked is
        # checked as before (libbtbb.a, for one, links without CONFIG_BT_ENABLED).
        family = variants["archive_family"](entry)
        if family in ("btdm", "btdm_flash", "ble_mesh", "ble_mesh_lc") and not variants["applies"](family, variant):
            continue
        name = key.split("::")[-1]
        if name not in symbols or symbols[name] == 0:  # absent, or an unresolved weak reference
            continue
        source = owners["owner"](ranges, starts, symbols[name]) or ""
        if "esp-idf/" in source and "libmain.a(" not in source and "/lib/esp32c3/" not in source \
                and "/lib_esp32c3_family/" not in source \
                and "wifi-abi/" not in source:
            counts["idf"] += 1  # an ESP-IDF source overrides the body in every image; placed by IDF
            continue
        archive = Path(entry.get("archive", "libnet80211.a")).name
        actual = region(symbols[name])
        if actual == "rom":
            counts["rom"] += 1
            continue
        condition = rules["condition"](archive, entry["section"])
        if archive in rules["SKIP_ARCHIVES"]:
            condition = rules["ALWAYS"] if entry["section"].startswith(".iram1") else None
        expected = "iram" if condition and holds(condition, config) else "flash"
        if Path(entry.get("source") or f"{name}.c").stem in forced:
            expected = "iram"
        counts[expected, actual] += 1
        if expected != actual:
            wrong.append({"body": key, "archive": archive, "section": entry["section"],
                          "expected": expected, "actual": actual, "address": hex(symbols[name])})
    report = {"checked": sum(v for k, v in counts.items() if k not in ("rom", "idf")), "rom": counts["rom"],
              "esp_idf_override": counts["idf"],
              "by_placement": {f"{k[0]}->{k[1]}": v for k, v in counts.items() if k not in ("rom", "idf")},
              "misplaced": wrong}
    if args.json:
        args.json.write_text(json.dumps(report, indent=1) + "\n")
    print(f"placement: {report['checked']} ledger bodies checked ({report['rom']} resolved to ROM); "
          f"{len(wrong)} misplaced; {report['by_placement']}")
    for w in wrong[:20]:
        print(f"  {w['body']} ({w['archive']} {w['section']}): expected {w['expected']}, linked in {w['actual']} {w['address']}")
    allowed = set(args.allow_misplaced)
    unexpected = [w for w in wrong if w["body"] not in allowed]
    stale = sorted(allowed - {w["body"] for w in wrong})
    if wrong and not unexpected:
        print(f"  all {len(wrong)} misplaced bodies are listed in --allow-misplaced")
    if stale:
        print(f"  NOTE {len(stale)} --allow-misplaced entries are placed correctly now; remove them: "
              + " ".join(stale))
    return 1 if unexpected else 0


if __name__ == "__main__":
    sys.exit(main())
