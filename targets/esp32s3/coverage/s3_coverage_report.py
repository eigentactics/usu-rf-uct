#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Map S3 coverage board logs (s3_coverage.c) onto the S3 ledger, with a linked-caller audit.

The coverage image compiles our libphy/libcoexist with -finstrument-functions. Each instrumented
function prints "COVER fn=0x... caller=0x..." once: its own address and the return address of its first
call. This resolves both against the image's ELF and keeps an observation only if:
  * fn is exactly the address of a function symbol of the ELF whose name is a libphy/libcoexist ledger
    key (catalog.c_name spelling), so the code that ran is ours (only our objects are instrumented);
  * caller is a real call site: the 3 bytes before it decode as call8/callx8 in the image (or, for a ROM
    caller, in the pinned ESP32-S3 ROM ELF), and it lies inside a function symbol of the image or the ROM.
    That is the linked-caller audit: a caller address that is not a return address of a call is
    rejected, and so is a caller that is not inside any function.
Linked is not reached: a ledger body that is linked from C but has no accepted COVER line is listed as
`linked_not_reached`; one the stock ROM script binds to ROM is listed as `rom_bound`.

    s3_coverage_report.py ELF LOG [LOG ...] --workload ID --output report.json

The report holds addresses and names only (no serial ports, hosts or MACs).
"""
import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "oracle" / "xtensa"))
from oracle import catalog  # noqa: E402

COVER = re.compile(rb"COVER fn=0x([0-9a-f]+) caller=0x([0-9a-f]+)")
DONE = re.compile(rb"COVER done functions=(\d+) overflow=(\d+)")
ROM_LO, ROM_HI = 0x40000000, 0x40060000
ARCHIVES = ("libphy.a", "libcoexist.a")


def tool(name):
    found = sorted(glob.glob(os.path.expanduser(f"~/.espressif/tools/xtensa-esp-elf/*/xtensa-esp-elf/bin/xtensa-esp32s3-elf-{name}")))
    if not found:
        raise SystemExit("no xtensa-esp32s3 toolchain under ~/.espressif/tools")
    return found[-1]


def rom_elf():
    found = sorted(glob.glob(os.path.expanduser("~/.espressif/tools/esp-rom-elfs/*/esp32s3_rev0_rom.elf")))
    return found[-1] if found else None


def functions(elf):
    """[(address, size, name)] of the function symbols, sorted."""
    out = subprocess.run([tool("nm"), "-n", "-S", "--defined-only", str(elf)], capture_output=True, text=True, check=True).stdout
    table = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[2] in "tTwW":
            table.append((int(parts[0], 16), int(parts[1], 16), parts[3]))
    return sorted(table)


def containing(table, address):
    for start, size, name in table:
        if start <= address < start + size:
            return name
    return None


def call_before(elf, address):
    """The mnemonic of the instruction ending at `address` if it is call8 or callx8 (3-byte encodings), else None."""
    out = subprocess.run([tool("objdump"), "-d", f"--start-address={address - 3:#x}", f"--stop-address={address:#x}", str(elf)],
                         capture_output=True, text=True).stdout
    for line in out.splitlines():
        found = re.match(r"\s*([0-9a-f]+):\s+(?:[0-9a-f]{2}\s?)+\s+(\S+)", line)
        if found and int(found.group(1), 16) == address - 3 and found.group(2) in ("call8", "callx8"):
            return found.group(2)
    return None


def ledger_names():
    entries = json.loads((REPO / "ledger/esp32s3.json").read_text())["entries"]
    return {catalog.c_name(key): key for key, entry in entries.items() if entry["archive"] in ARCHIVES}, entries


def map_sections(mapfile):
    """[(start, end, 'archive(member):section')] of the input sections in a GNU ld map, for callers in code that has
    no function symbol (a stripped local function of a retail archive)."""
    out, pending = [], None
    for line in Path(mapfile).read_text(errors="replace").splitlines():
        found = re.match(r"^ (\.\S+)\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S+)", line)
        if pending and not found:
            found = re.match(r"^\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S+)", line)
            if found:
                out.append((int(found.group(1), 16), int(found.group(1), 16) + int(found.group(2), 16),
                            f"{Path(found.group(3)).name}:{pending}"))
            pending = None
            continue
        if found:
            out.append((int(found.group(2), 16), int(found.group(2), 16) + int(found.group(3), 16), f"{Path(found.group(4)).name}:{found.group(1)}"))
            pending = None
        else:
            alone = re.match(r"^ (\.\S+)$", line)
            pending = alone.group(1) if alone else None
    return sorted(row for row in out if row[1] > row[0])


def report(elf, logs, workload, audit=None, mapfile=None):
    names, entries = ledger_names()
    table = functions(elf)
    by_address = {start: name for start, _, name in table}
    rom = rom_elf()
    rom_table = functions(rom) if rom else []
    sections = map_sections(mapfile) if mapfile else []
    seen, rejected, done = {}, [], []
    for log in logs:
        data = Path(log).read_bytes()
        done += [(int(a), int(b)) for a, b in DONE.findall(data)]
        for fn_hex, caller_hex in COVER.findall(data):
            fn, caller = int(fn_hex, 16), int(caller_hex, 16)
            symbol = by_address.get(fn)
            key = names.get(symbol)
            if key is None:
                rejected.append(dict(fn=hex(fn), caller=hex(caller), why=f"not a ledger body's address ({symbol})"))
                continue
            if caller == 0:
                continue                                   # claimed slot printed before its caller was written
            in_rom = ROM_LO <= caller < ROM_HI
            where = (rom if in_rom else elf)
            caller_fn = containing(rom_table if in_rom else table, caller)
            if not caller_fn and not in_rom:              # code without a function symbol: name its input section
                caller_fn = next((name for start, end, name in sections if start <= caller < end), None)
            insn = call_before(where, caller) if where else None
            if not caller_fn or not insn:
                rejected.append(dict(fn=hex(fn), caller=hex(caller), key=key,
                                     why="caller is not inside a function" if not caller_fn else "no call8/callx8 ends at the caller"))
                continue
            row = seen.setdefault(key, dict(function_address=hex(fn), symbol=symbol, observations=[]))
            obs = dict(caller=caller_fn, site=hex(caller - 3), insn=insn, in_rom=in_rom, log=Path(log).name)
            if obs not in row["observations"]:
                row["observations"].append(obs)
    ours, retail = set((audit or {}).get("ours_linked", ())), set((audit or {}).get("retail_linked", ()))
    rom_names = set((audit or {}).get("rom_bound", ()))
    # our linked bodies: the audit's own list, or (audits before it kept one) the ledger-named symbols less the retail
    # libphy functions the audit lists as still linked and the ROM-bound ones
    phy_listed = bool((audit or {}).get("phy_names_listed"))

    def ours_linked(name):
        if name in ours:
            return True
        return (entries[names[name]]["archive"] == "libphy.a" and not phy_listed
                and name not in retail and name not in rom_names)
    linked = {names[name] for _, _, name in table if name in names and ours_linked(name)}
    rom_bound = sorted(set((audit or {}).get("rom_bound", [])))
    return dict(
        image_elf_sha256=hashlib.sha256(Path(elf).read_bytes()).hexdigest(), workload=workload,
        cover_done=done[-1] if done else None,
        reached=dict(sorted(seen.items())), reached_count=len(seen),
        linked_from_c=len(linked), linked_not_reached=sorted(linked - set(seen)),
        rom_bound=rom_bound, rejected=rejected,
        by_archive={a: sum(1 for k in seen if entries[k]["archive"] == a) for a in ARCHIVES})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("elf", type=Path)
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--workload", required=True)
    parser.add_argument("--audit", type=Path, help="build_radio.py's audit JSON (for the ROM-bound names)")
    parser.add_argument("--map", type=Path, help="the image's link map: names callers in code without a function symbol")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    audit = None
    if args.audit:
        raw = json.loads(args.audit.read_text())
        audit = dict(rom_bound=[*raw.get("libphy", {}).get("ours_bound_to_rom", []),
                                *raw.get("libcoexist", {}).get("ours_bound_to_rom", [])],
                     ours_linked=[catalog.c_name(n) for lib in ("libphy", "libcoexist")
                                  for n in raw.get(lib, {}).get("ours_linked_from_c_names", [])],
                     retail_linked=[catalog.c_name(n) for n in raw.get("libphy", {}).get("retail_functions_linked", [])],
                     phy_names_listed="ours_linked_from_c_names" in raw.get("libphy", {}))
    result = report(args.elf, args.logs, args.workload, audit, args.map)
    args.output.write_text(json.dumps(result, indent=1) + "\n")
    print(f"reached {result['reached_count']} ledger bodies ({result['by_archive']}); linked from C {result['linked_from_c']}, "
          f"linked not reached {len(result['linked_not_reached'])}; rejected COVER lines {len(result['rejected'])}; done {result['cover_done']}")


if __name__ == "__main__":
    main()
