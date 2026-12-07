#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Turn a wrap-trace board log (tools/wrap_trace.py) into coverage.json, keeping only attributable callers.

For each COVER fn=F caller=RA line the trampoline recorded, the caller counts only when the instruction
that ends at RA in the traced image is a call that can reach F: `jal ra, <__wrap_F or F>`, a
`jalr ra, ...` (indirect: any target), or the `auipc ra/t1 + jalr` pair of a `call` whose target is
__wrap_F or F. A body entered by a tail jump leaves its grand-caller's RA, which ends no such call
to F: it is recorded as "reached, caller unattributed" and does not count.

Checks reported beside the reach rows:
  t0 scan       for every wrapped body, whether the retail body reads t0 (x5) before writing it on its
                straight entry path (informational: the trampoline restores t0, so nothing depends on it);
  controls      wrapped --control symbols must have empty slots (a negative control);
  linked        trampolines linked vs wrapped (WRAPTRACE line).

    python3 -B tools/wrap_trace_report.py ELF SERIAL WRAPPED_JSON --output coverage.json
"""
import argparse
import bisect
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import retail_arity  # noqa: E402

BIN = sorted(Path.home().glob(".espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin"))
COVER = re.compile(r"^COVER fn=0x([0-9a-f]+) caller=0x([0-9a-f]+)$")
WRAPTRACE = re.compile(r"^WRAPTRACE linked=(\d+) seen=(\d+)$")
SUFFIX = re.compile(r"(\.(constprop|isra|part)\.\d+)+$")


def symbols(elf):
    out = subprocess.run([str(BIN[-1] / "riscv32-esp-elf-nm"), "-n", "--defined-only", "-S", str(elf)],
                         capture_output=True, text=True, check=True).stdout
    table, by_name = [], {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[2] in "tTwW":
            address, size = int(parts[0], 16), int(parts[1], 16)
            table.append((address, size, parts[3]))
            by_name.setdefault(parts[3], address)
    table.sort()
    return table, by_name


def containing(table, address):
    i = bisect.bisect_right([t[0] for t in table], address) - 1
    if i >= 0 and table[i][0] <= address < table[i][0] + max(table[i][1], 1):
        return table[i][2]
    return None


ROM = (0x40000000, 0x40060000)
# The mask ROM is not in the application ELF; ESP-IDF ships its code as esp-rom-elfs. Chip revision
# v0.3/v0.4 boards run the rev3 ROM.
ROM_ELF = sorted(Path.home().glob(".espressif/tools/esp-rom-elfs/*/esp32c3_rev3_rom.elf"))


def call_before(elf, ra):
    """The instruction(s) ending at RA: [(address, mnemonic, operand text)] from objdump (the ROM ELF
    for a return address inside the mask ROM)."""
    if ROM[0] <= ra < ROM[1]:
        if not ROM_ELF:
            return []
        elf = ROM_ELF[-1]
    out = subprocess.run([str(BIN[-1] / "riscv32-esp-elf-objdump"), "-d", "--no-show-raw-insn",
                          f"--start-address={ra - 8:#x}", f"--stop-address={ra:#x}", str(elf)],
                         capture_output=True, text=True).stdout
    rows = []
    for line in out.splitlines():
        m = re.match(r"^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$", line)
        if m:
            rows.append((int(m[1], 16), m[2], m[3]))
    return rows


def attributable(rows, ra, targets):
    """(ok, how): does the instruction ending at RA call one of TARGETS (addresses)?"""
    if not rows:
        return False, "no instruction before ra"
    last = rows[-1]
    op, text = last[1], last[2]
    if op in ("jal", "c.jal"):
        m = re.search(r"\b([0-9a-f]{8})\b", text)
        if m and int(m[1], 16) in targets:
            return True, "jal"
        return False, f"jal to another target ({text.strip()})"
    if op in ("jalr", "c.jalr"):
        if len(rows) >= 2 and rows[-2][1] == "auipc":
            m = re.search(r"<([^>+]+)", text) or re.search(r"<([^>+]+)", rows[-2][2])
            # objdump annotates the pair's resolved target when it can; otherwise treat as indirect.
            if m:
                return (True, "call") if m[1].startswith("__wrap_") or m[1] in TARGET_NAMES else \
                    (False, f"call to {m[1]}")
        return True, "jalr (indirect)"
    return False, f"{op} before ra (tail entry)"


TARGET_NAMES = set()


TEMPS = ("t0", "t1", "t2", "t3", "t4", "t5", "t6")


def temps_read_first(archive_funcs, member, name):
    """The temporaries (t0-t6) the retail body reads before writing them on its straight entry path,
    up to the first branch or jump. A body that relied on a caller's t-register would use a
    non-standard convention. Returns None if the body is not found."""
    fn = archive_funcs.get((member, name))
    if fn is None:
        return None
    written, read = set(), set()
    for ins in fn.insns:
        regs = ins.ops
        dest, sources = (regs[0], regs[1:]) if regs else (None, [])
        if ins.op.startswith(("s", "c.s")) and not ins.op.startswith(("sl", "sr", "su", "c.sl", "c.sr", "c.su")):
            dest, sources = None, regs  # stores read every register operand
        for t in TEMPS:
            if t not in written and any(re.search(r"\b%s\b" % t, s) for s in sources):
                read.add(t)
        if dest in TEMPS:
            written.add(dest)
        if ins.op.startswith(("b", "c.b", "j", "c.j", "ret", "c.jr", "jr", "tail", "call", "mret")):
            break
    return sorted(read)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("elf", type=Path)
    ap.add_argument("serial", type=Path)
    ap.add_argument("wrapped", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args(argv)
    wrapped = json.loads(args.wrapped.read_text())["wrapped"]
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    table, by_name = symbols(args.elf)
    by_symbol = {row["symbol"]: row for row in wrapped}
    by_key_symbol = {row["key"]: row["symbol"] for row in wrapped if row["key"]}
    address_to_symbol = {by_name[s]: s for s in by_symbol if s in by_name}
    lines = args.serial.read_bytes().decode(errors="replace").splitlines()
    linked = seen = None
    observations = []
    for line in lines:
        if (m := WRAPTRACE.match(line.strip())):
            linked, seen = int(m[1]), int(m[2])
        elif (m := COVER.match(line.strip())):
            pair = (int(m[1], 16), int(m[2], 16))
            # Images without the probe dump every 2 s (c3w_task.c): count each (body, return address) once.
            if pair not in observations:
                observations.append(pair)
    if linked is None:
        raise SystemExit("no WRAPTRACE line: was the image built with C3_WRAP_TRACE_DIR and did the probe finish?")
    reached, unattributed, unknown = [], [], []
    for fn, ra in observations:
        symbol = address_to_symbol.get(fn)
        if symbol is None:
            unknown.append({"fn": hex(fn), "ra": hex(ra)})
            continue
        row = by_symbol[symbol]
        TARGET_NAMES.clear()
        TARGET_NAMES.update({symbol, "__wrap_" + symbol})
        targets = {by_name.get(symbol), by_name.get("__wrap_" + symbol)} - {None}
        ok, how = attributable(call_before(args.elf, ra), ra, targets)
        caller = containing(table, ra - 2)
        caller = SUFFIX.sub("", caller) if caller else hex(ra)
        in_rom = ROM[0] <= ra < ROM[1]
        if ok and (not caller.startswith("0x") or in_rom):
            key = row["key"]
            if key and key in ledger:
                reached.append({"key": key, "member": ledger[key]["member"], "coverage": ledger[key]["coverage"],
                                "caller": caller, "how": how})
            else:
                reached.append({"control": symbol, "caller": caller, "how": how})
        else:
            unattributed.append({"symbol": symbol, "caller": caller, "why": how})
    # One row per body: the first attributable caller; a body is unattributed only if no observation
    # of it was attributable.
    first = {}
    for r in reached:
        first.setdefault(r.get("key") or r.get("control"), r)
    reached = list(first.values())
    seen_ok = {r.get("control") or by_key_symbol.get(r.get("key")) for r in reached}
    merged = {}
    for u in unattributed:
        if u["symbol"] not in seen_ok:
            merged.setdefault(u["symbol"], u)
    unattributed = list(merged.values())
    controls = {row["symbol"]: ("reached" if any(r.get("control") == row["symbol"] for r in reached) or
                                any(u["symbol"] == row["symbol"] for u in unattributed) else "empty")
                for row in wrapped if row.get("control")}
    # t0 scan over the retail bodies of the wrapped ledger entries
    t0 = {}
    archives = {}
    idf = os.environ.get("IDF_PATH")
    if idf:
        import coverage_unsafe
        for row in wrapped:
            if not row["key"]:
                continue
            entry = ledger[row["key"]]
            archive = Path(entry.get("archive", "libnet80211.a")).name
            if archive not in archives:
                funcs = retail_arity.load(coverage_unsafe.archive_path(archive))
                archives[archive] = {(f.member, f.name): f for f in funcs}
            t0[row["key"]] = temps_read_first(archives[archive], entry["member"], row["key"].split("::")[-1].split("@")[0])
    result = {"schema": "c3-wrap-trace-coverage/1", "probe": {"functions": len({fn for fn, _ in observations}), "overflow": 0},
              "reached": len(reached), "reached_bodies": [r for r in reached if "key" in r],
              "wrap_trace": {"wrapped": len(wrapped), "linked": linked, "seen": seen,
                             "unattributed": unattributed, "unknown_addresses": unknown,
                             "controls": controls,
                             "retail_reads_t0_on_entry": sorted(k for k, v in t0.items() if v and "t0" in v),
                             "retail_reads_temporaries_on_entry": {k: v for k, v in sorted(t0.items()) if v},
                             "t0_scanned": len(t0)}}
    args.output.write_text(json.dumps(result, indent=1) + "\n")
    print(f"wrap trace: {linked} linked of {len(wrapped)} wrapped, {seen} seen; {len(result['reached_bodies'])} "
          f"attributable, {len(unattributed)} unattributed; controls {controls}; "
          f"t0 read on entry: {len(result['wrap_trace']['retail_reads_t0_on_entry'])} of {len(t0)}; "
          f"any t0-t6 read on entry: {len(result['wrap_trace']['retail_reads_temporaries_on_entry'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
