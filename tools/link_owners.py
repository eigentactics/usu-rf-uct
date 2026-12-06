#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Check who supplied every reconstructed function in a linked image.

For each ledger entry (ledger/esp32c3.json) whose symbol is in the ELF,
find the input object that contributed its address (from the linker map) and
require it to come from libmain, i.e. the C replacement. A retail archive
supplying a replaced function means the reconstruction silently lost to the
blob. ESP-IDF's own sources legitimately override some blob functions (weak
defaults in the blob, e.g. phy_get_tsens_value in esp_phy); those are listed
separately. Also reports, per archive, how many ledger bodies the image links.

    python3 -B tools/link_owners.py BUILD_DIR [--json OUT]
"""
import argparse
import bisect
import collections
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

ROOT = Path(__file__).resolve().parent.parent
# Archives that hold our C: libmain, and libbtdm_app_c3.a, the reconstructed IRAM controller's
# data, kept in a separate archive so that ESP-IDF's _bt_controller_* SURROUND regions can hold it
# (targets/esp32c3/baseline/main/btdm_regions.lf; evidence/data-members/README.md).
# The C: libmain/libbtdm_app_c3 members, and libmain objects the link names directly
# (targets/esp32c3/baseline/CMakeLists.txt C3_WEAK_DEFAULT_PINS: a replacement of an ESP-IDF weak default).
C_ARCHIVES = ("libmain.a(", "libbtdm_app_c3.a(", "/__idf_main.dir/")
C_MEMBER = re.compile(r"(?:(?:libmain|libbtdm_app_c3)\.a\(|/__idf_main\.dir/(?:[^()]*/)?)([^/()]+)\.obj\)?$")


def is_c(source):
    return source is not None and any(a in source for a in C_ARCHIVES)


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


def map_ranges(map_text):
    """(start, end, object) for every input section with a size, sorted by start."""
    body = map_text.split("Linker script and memory map\n", 1)[1].split("Cross Reference Table\n", 1)[0]
    ranges = []
    lines = body.splitlines()
    for index, line in enumerate(lines):
        match = re.match(r"^\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S.*\.(?:o|obj|a\(.*\)))\s*$", line)
        if not match:
            # Section name and address on one line: " .text.foo  0x... 0x... obj"
            match = re.match(r"^ \S+\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S.*\.(?:o|obj|a\(.*\)))\s*$", line)
        if match:
            start, size = int(match[1], 16), int(match[2], 16)
            if size:
                ranges.append((start, start + size, match[3].strip()))
    ranges.sort()
    return ranges


def owner(ranges, starts, address):
    index = bisect.bisect_right(starts, address) - 1
    if index >= 0 and ranges[index][0] <= address < ranges[index][1]:
        return ranges[index][2]
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--allow-retail", nargs="*", default=[],
                        help="ledger functions known to stay retail (guarded pilots)")
    args = parser.parse_args()
    elf = args.build / "c3_diagnostic.elf"
    ranges = map_ranges((args.build / "c3_diagnostic.map").read_text())
    starts = [r[0] for r in ranges]
    symbols, data_symbols = {}, {}
    for line in subprocess.check_output([tool("nm"), "--defined-only", str(elf)], text=True).splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in "TtWw":
            symbols.setdefault(parts[2], int(parts[0], 16))
        elif len(parts) == 3 and parts[1] in "BbDdRrSsGgVvCc":
            data_symbols.setdefault(parts[2], int(parts[0], 16))
    entries = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    linked = collections.Counter()
    total = collections.Counter()
    retail_owned, idf_owned, unknown = [], [], []
    # Prefixed keys ("btdm_flash::NAME", "ble_mesh_lc::NAME") name the same symbol in another
    # archive build. Check each against the build that links its archive, as graded_built_audit.py
    # decides it from the sdkconfig; unprefixed keys are checked whenever their symbol is linked.
    variants = runpy.run_path(str(ROOT / "tools/graded_built_audit.py"), run_name="link_owner_variants")
    config = args.build / "sdkconfig"
    variant = variants["sdkconfig_variant"](config.read_text()) if config.is_file() else None
    for key, entry in entries.items():
        archive = Path(entry.get("archive", "libnet80211.a")).name
        if "log_compressed/" in entry.get("archive", ""):
            archive = "log_compressed/" + archive
        total[archive] += 1
        name = key.split("::")[-1]
        if name != key and (variant is None or
                            not variants["applies"](variants["archive_family"](entry), variant)):
            continue
        if name not in symbols:
            continue
        linked[archive] += 1
        source = owner(ranges, starts, symbols[name])
        if source is None:
            unknown.append(key)
        elif is_c(source):
            pass
        elif source.startswith("wifi-abi/") or "/lib/esp32c3/" in source or "/lib_esp32c3_family/" in source:
            retail_owned.append((key, archive, source))
        else:
            idf_owned.append((key, archive, source))
    # Data rows (data_entries, graded by data_verify.py): the linked object must come from the C too.
    data_linked, data_retail = 0, []
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())
    for key, entry in ledger.get("data_entries", {}).items():
        if variant is not None and not variants["applies"](variants["archive_family"](entry), variant):
            continue
        name = key.split("::")[-1]
        if name not in data_symbols:
            continue
        data_linked += 1
        source = owner(ranges, starts, data_symbols[name])
        if not is_c(source):
            data_retail.append((key, Path(entry["archive"]).name, source or "(unknown)"))
    report = {
        "data_linked": data_linked,
        "data_not_c": data_retail,
        "linked": {a: f"{linked[a]}/{total[a]}" for a in sorted(total)},
        "linked_total": sum(linked.values()),
        "retail_owned": retail_owned,
        "idf_owned": idf_owned,
        "owner_unknown": unknown,
    }
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    for archive in sorted(total):
        print(f"{archive:24} {linked[archive]:5}/{total[archive]:<5} linked")
    print(f"linked ledger bodies: {report['linked_total']}; retail-owned: {len(retail_owned)}; "
          f"ESP-IDF source: {len(idf_owned)}; owner unknown: {len(unknown)}")
    for name, archive, source in retail_owned:
        print(f"  RETAIL {name} ({archive}) from {source}")
    for name, archive, source in idf_owned:
        print(f"  IDF    {name} ({archive}) from {source.split('/')[-1]}")
    if unknown[:10]:
        print("  unknown owner:", " ".join(unknown[:10]))
    print(f"linked data rows: {data_linked}; not from C: {len(data_retail)}")
    for key, archive, source in data_retail:
        print(f"  DATA   {key} ({archive}) from {source.split('/')[-1]}")
    unexpected = [r for r in retail_owned + data_retail if r[0] not in set(args.allow_retail)]
    if unexpected:
        print(f"FAIL {len(unexpected)} replaced function(s) linked from retail archives")
    return 1 if unexpected else 0


if __name__ == "__main__":
    raise SystemExit(main())
