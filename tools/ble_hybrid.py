#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build a hybrid BLE workload image that keeps whole retail controller members.

Bisects a board failure of the reconstructed controller: the named members of the
variant's controller archive keep their retail code and data, and every C source that
defines one of their global functions is left out (C3_DROP_SOURCES). Run the image with
tools/ble-board-pair.py; halve the member list until the failing member is found.

    python3 -B tools/ble_hybrid.py --variant removed-flash --keep lld_adv.o llm_adv.o
    python3 -B tools/ble_hybrid.py --variant removed-flash --keep-all-but lld_adv.o
    python3 -B tools/ble_hybrid.py --variant removed-flash --keep-function r_rwip_time_get
    python3 -B tools/ble_hybrid.py --variant removed-flash --list-members

--keep-function keeps single retail bodies (C3_BTDM_KEEP_RETAIL_FUNCTIONS) and drops
their C sources, for bisection inside a member.

Prints the image path and a JSON summary; the build lands in local/ble-hybrid/<hash>.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parent.parent
IDF = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
ARCHIVES = runpy.run_path(str(ROOT / "tools/archive-out/archives.py"), run_name="ble_hybrid_archives")
LIB = IDF / "components/bt/controller/lib_esp32c3_family/esp32c3"
DIRS = (ROOT / "targets/esp32c3/baseline/main/rate_helpers", ROOT / "targets/esp32c3/baseline/main/btdm_flash_helpers")


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


def member_globals(archive):
    """{member: set(global function names)} from nm over the retail archive."""
    out, member = {}, None
    for line in subprocess.check_output([tool("nm"), "--defined-only", str(archive)], text=True,
                                        stderr=subprocess.DEVNULL).splitlines():
        if line.endswith(":") and not line.startswith(" "):
            member = line[:-1]
            out[member] = set()
        elif member and len(line.split()) == 3 and line.split()[1] in "TW":
            out[member].add(line.split()[2])
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--variant", choices=("removed", "removed-flash"), default="removed-flash")
    parser.add_argument("--keep", nargs="*", default=[], help="members to keep retail")
    parser.add_argument("--keep-all-but", nargs="*", help="keep every code member except these")
    parser.add_argument("--keep-function", nargs="*", default=[], help="single functions to keep retail")
    parser.add_argument("--list-members", action="store_true")
    args = parser.parse_args()
    flash = args.variant == "removed-flash"
    archive = LIB / ("libbtdm_app_flash.a" if flash else "libbtdm_app.a")
    globals_by_member = {m: g for m, g in member_globals(archive).items() if g}
    if args.list_members:
        for member, names in sorted(globals_by_member.items()):
            print(f"{member} {len(names)}")
        return
    keep = set(args.keep)
    if args.keep_all_but is not None:
        keep = set(globals_by_member) - set(args.keep_all_but)
    unknown = keep - set(globals_by_member)
    if unknown:
        raise SystemExit(f"not code members of {archive.name}: {sorted(unknown)}")
    unknown = set(args.keep_function) - set().union(*globals_by_member.values())
    if unknown:
        raise SystemExit(f"not global functions of {archive.name}: {sorted(unknown)}")
    names = {name for m in keep for name in globals_by_member[m]} | set(args.keep_function)
    drop = sorted({str(d / f"{name}.c") for name in names for d in DIRS if (d / f"{name}.c").is_file()})
    # integration.cmake names btdm_flash_helpers/ through tools/leaf-campaign/../../
    alias = str(ROOT / "tools/leaf-campaign/../../targets/esp32c3/baseline/main/btdm_flash_helpers")
    drop += [s.replace(str(DIRS[1]), alias) for s in drop if s.startswith(str(DIRS[1]))]
    key = " ".join(sorted(keep) + ["fn:" + f for f in sorted(args.keep_function)])
    variant = hashlib.sha256((args.variant + " " + key).encode()).hexdigest()[:12]
    build = ROOT / "local/ble-hybrid" / variant
    build.mkdir(parents=True, exist_ok=True)
    drop_file = build / "drop-sources.txt"
    drop_file.write_text("".join(f"{s}\n" for s in drop))
    selection = subprocess.check_output(["python3", "-B", str(ROOT / "tools/leaf-campaign/integration_targets.py")],
                                        text=True).split()
    defaults = [ROOT / "targets/esp32c3/baseline/sdkconfig.defaults", ROOT / "targets/esp32c3/baseline/sdkconfig.ble"]
    if flash:
        defaults.append(ROOT / "targets/esp32c3/baseline/sdkconfig.ble-flash")
    (build / "sdkconfig").unlink(missing_ok=True)
    cmd = ["idf.py", "-C", str(ROOT / "targets/esp32c3/baseline"), "-B", str(build), "-D", f"SDKCONFIG={build}/sdkconfig",
           "-D", "SDKCONFIG_DEFAULTS=" + ";".join(map(str, defaults)), "-D", "C3_BLE_WORKLOAD=ON",
           "-D", f"C3_BLE_VARIANT=hybrid-{variant}", "-D", "C3_GETTER_PILOT=OFF", "-D", "C3_BULK_SCAN_API=OFF",
           "-D", "C3_QUEUE_WRAPPERS=OFF", "-D", "C3_RATE_PROBE=OFF", "-D", "C3_FREE_BSS_PROBE=OFF",
           "-D", "C3_CLEAR_BSS_PROBE=OFF", "-D", "C3_FREE_BSS_SOURCE=", "-D", "C3_CLEAR_BSS_SOURCE=",
           "-D", "C3_COVERAGE=OFF", "-D", "C3_LINK_GROUP=ON", "-D", "C3_RATE_HELPERS=" + ";".join(selection),
           "-D", f"C3_BTDM_KEEP_RETAIL_MEMBERS={';'.join(sorted(keep))}", "-D", f"C3_DROP_SOURCES={drop_file}",
           "-D", f"C3_BTDM_KEEP_RETAIL_FUNCTIONS={';'.join(sorted(args.keep_function))}",
           # Archive-out (tools/archive-out/archives.py): every 'out' archive stays out; a kept
           # libbtdm_app.a member brings libbtdm_app.a back in (with the loud C3_ARCHIVE_IN warning).
           "-D", "C3_ARCHIVE_OUT=" + ";".join(ARCHIVES["out_list"](
               ARCHIVES["load"](), os.environ.get("C3_ARCHIVE_OUT", ""),
               ";".join(["libbtdm_app.a"] if keep or args.keep_function else []))),
           "build"]
    with (build / "build.log").open("w") as log:
        code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT).returncode
    summary = {"variant": args.variant, "keep": sorted(keep), "keep_functions": sorted(args.keep_function),
               "dropped_sources": len(drop), "build": str(build),
               "built": code == 0}
    if code == 0:
        image = build / "c3_diagnostic.bin"
        summary.update(image=str(image), image_sha256=hashlib.sha256(image.read_bytes()).hexdigest())
    (build / "hybrid.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    return 0 if code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
