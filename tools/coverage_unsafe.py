#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""List reconstructed bodies that -finstrument-functions would break: retail reads or forwards
more argument registers than the C definition declares.

Some reconstructions declare fewer parameters than the retail body takes and still match it,
because the extra argument registers pass through untouched: `uint32_t phy_dig_reg_backup(void)
{ return rom_phy_dig_reg_backup(); }` tail-calls ROM with the caller's a0/a1 still in place.
Instrumented, the hook call runs first and clobbers them (the C3 reach lane's first libphy coverage
build faulted storing through a1 = the hook's caller address). Such a body is correct at the ABI
level but cannot be instrumented; its reach needs the trace method.

For every ledger body of the given archives this compares the retail entry registers that
tools/retail_arity.py finds read, or forwarded unchanged into a call or tail call whose callee takes
that register (its reconstructed C definition says so) or whose arity is unknown (ROM, IDF: fail
closed), with the parameter count of the C definition. Prints the
unsafe stems, one per line, or with --exclusions as "!STEM" arguments for coverage_sources.py.

    python3 -B tools/coverage_unsafe.py libpp.a libphy.a libcoexist.a libcore.a [--exclusions] [--json OUT]

Needs IDF_PATH (the pinned archives) and the RISC-V binutils on PATH.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import retail_arity  # noqa: E402

ARCHIVE_DIRS = ("components/esp_wifi/lib/esp32c3", "components/esp_phy/lib/esp32c3",
                "components/esp_coex/lib/esp32c3", "components/bt/controller/lib_esp32c3_family/esp32c3",
                "components/bt/esp_ble_mesh/lib/lib/esp32c3")
COMMENTS = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)


def archive_path(name):
    idf = Path(os.environ["IDF_PATH"])
    for d in ARCHIVE_DIRS:
        if (idf / d / name).is_file():
            return idf / d / name
    raise SystemExit(f"{name} not found under $IDF_PATH")


def c_params(source, name):
    """Parameter count of NAME's definition in SOURCE: None if not found, -1 if variadic."""
    text = COMMENTS.sub(" ", source.read_text(errors="replace"))
    for m in re.finditer(r"\b" + re.escape(name) + r"\s*\(([^;{)]*)\)\s*\{", text):
        params = m.group(1).strip()
        if "..." in params:
            return -1
        if params in ("", "void"):
            return 0
        return params.count(",") + 1
    return None


def used_registers(taint, arity_of):
    """Entry registers the retail body reads, or forwards unchanged into callee parameter j where
    the callee takes j (arity_of(callee) > j) or its arity is unknown (None: fail closed)."""
    regs = set(taint["reads"])
    for callee, j, origins in taint["forwards"]:
        n = arity_of(callee) if callee else None
        if n is None or n < 0 or j < n:
            regs |= set(origins)
    return regs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("archives", nargs="+")
    ap.add_argument("--exclusions", action="store_true", help='print "!STEM" arguments for coverage_sources.py')
    ap.add_argument("--json", type=Path)
    args = ap.parse_args(argv)
    entries = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    # Callee arities from every reconstructed C definition (the C the image links in their place).
    arities = {}
    for key, entry in entries.items():
        source = ROOT / entry["source"] if entry.get("source") else None
        if source and source.is_file():
            n = c_params(source, key.split("::")[-1].split("@")[0])
            if n is not None:
                arities.setdefault(key.split("::")[-1].split("@")[0], n)
    rows = {}
    for archive in args.archives:
        funcs = retail_arity.load(archive_path(archive))
        taint = retail_arity.analyse(funcs)
        by_key = {(member, name): t for (member, name), t in taint.items()}
        for key, entry in entries.items():
            if Path(entry.get("archive", "libnet80211.a")).name != archive or not entry.get("source"):
                continue
            name = key.split("::")[-1].split("@")[0]
            t = by_key.get((entry["member"], name))
            source = ROOT / entry["source"]
            declared = c_params(source, Path(source).stem) if source.is_file() else None
            if declared is None and source.is_file():
                declared = c_params(source, name)
            if t is None or declared is None:
                rows[key] = {"stem": source.stem, "unsafe": True,
                             "why": "retail body or C definition not found (fail closed)"}
                continue
            used = used_registers(t, arities.get)
            need = max(used) + 1 if used else 0
            unsafe = declared >= 0 and need > declared
            rows[key] = {"stem": source.stem, "unsafe": unsafe, "declared": declared, "retail_uses": sorted(used)}
    unsafe = sorted({r["stem"] for r in rows.values() if r["unsafe"]})
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1, sort_keys=True) + "\n")
    print(("\n".join("!" + s for s in unsafe)) if args.exclusions else "\n".join(unsafe))
    print(f"{len(unsafe)} unsafe of {len(rows)} bodies", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
