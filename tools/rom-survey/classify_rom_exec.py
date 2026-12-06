#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Classify each rev3 mask-ROM function as executable in the emulator or not.

Executable means pure compute: the function and every ROM function it can reach
by direct calls touch only registers, the stack, memory passed to them, ROM
.rodata and ROM's own .data/.bss (which rom_image.py initialises the way ROM
_init does). Anything that may touch MMIO, interrupts, CSRs, flash or cache, or
that calls through a RAM function table (whose contents the app supplies at run
time), stays stubbed.

The scan is static and deliberately conservative. For each function it records:

  mmio          a lui (plus the following addi/load/store offset, +-2 KiB) that
                forms an address in a peripheral, RTC, cache/flash-mapped or
                external-memory window (MMIO_WINDOWS below)
  system        csr*/mret/wfi/ecall/ebreak/fence.i (interrupt state, counters, traps)
  indirect_call jalr through a register other than a return (`ret`), except a
                switch jump table: `jr rX` where rX was loaded by `lw rX,0(rY)`
                and rY was produced by `add` (GCC's table dispatch); the
                emulator also refuses, at run time, any MMIO access made from ROM
  unknown_insn  an instruction objdump could not decode (.insn/.short/unimp
                inside the body)
  hw_subsystem  the function's subsystem (rom_functions.json) is hardware by
                nature: flash, cache/MMU, GPIO, UART/USB, eFuse, crypto
                accelerators, interrupt controller, RTC, boot/vectors
  callee:NAME   a direct callee (transitively) that is not executable

A function is executable when it has no reason of its own and all its direct
callees are executable (fixed point over the call graph; cycles are resolved
optimistically only if every member is otherwise clean).

  python3 -B tools/rom-survey/classify_rom_exec.py            # write rom_exec.json, print counts
  python3 -B tools/rom-survey/classify_rom_exec.py --check    # exit 1 if rom_exec.json is stale
"""
import argparse
import collections
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROM_ELF = Path.home() / ".espressif/tools/esp-rom-elfs/20260528/esp32c3_rev3_rom.elf"
OUT = HERE / "rom_exec.json"

# Address windows a pure function never forms (ESP32-C3 TRM memory map).
MMIO_WINDOWS = (
    (0x60000000, 0x600D1000, "peripheral"),     # APB/AHB peripherals incl. SYSCON, RTC_CNTL, I2C, MAC, BB
    (0x50000000, 0x50002000, "rtc_slow_mem"),
    (0x3C000000, 0x3C800000, "dcache_flash"),   # flash/PSRAM data via cache
    (0x42000000, 0x42800000, "icache_flash"),
)
HW_SUBSYSTEMS = {
    "spi_flash", "cache_mmu", "gpio", "uart_usb_serial_loader", "efuse", "crypto_and_secboot",
    "riscv_intc", "rtc_and_reset", "boot_and_vectors", "ets_sys_and_boot",
}
SYSTEM = re.compile(r"^(csr\w*|mret|sret|uret|wfi|ecall|ebreak|fence\.i|rdcycle\w*|rdtime\w*|rdinstret\w*)$")
NO_DEST = {"sw", "sh", "sb", "j", "jr", "ret", "beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez",
           "bltz", "bgez", "blez", "bgtz", "bgt", "ble", "bgtu", "bleu", "fence", "nop", "c.nop"}


def tool(name):
    exe = "riscv32-esp-elf-" + name
    found = shutil.which(exe)
    if found:
        return found
    matches = sorted((Path.home() / ".espressif/tools/riscv32-esp-elf").glob(f"*/riscv32-esp-elf/bin/{exe}"))
    if not matches:
        raise SystemExit(f"{exe} not found: source ~/esp/esp-idf/export.sh")
    return str(matches[-1])


def disassemble(elf):
    """Map address -> (mnemonic, operand list) for every decoded ROM instruction."""
    text = subprocess.check_output([tool("objdump"), "-d", "--no-show-raw-insn", str(elf)], text=True)
    out = {}
    for line in text.splitlines():
        m = re.match(r"^\s*([0-9a-f]+):\s+(\S+)\s*([^#<]*)", line)
        if not m:
            continue
        ops = [o.strip() for o in m.group(3).split(",") if o.strip()]
        out[int(m.group(1), 16)] = (m.group(2), ops)
    return out


def window(address):
    for lo, hi, label in MMIO_WINDOWS:
        if lo <= address < hi:
            return label
    return None


def is_table_load(src):
    """`lw rX,0(rY)` with rY = index + table base (GCC switch dispatch)."""
    mnem, ops, sources = src
    if mnem != "lw" or len(ops) != 2:
        return False
    base = re.match(r"^(-?\w+)\((\w+)\)$", ops[1])
    if not base or int(base.group(1), 0) != 0:
        return False
    producer = sources.get(base.group(2))
    return bool(producer and producer[0] in ("add", "c.add"))


def is_return_copy(src):
    """`mv t0,ra` before a nested jal, then `jr t0` (libgcc's hand-written division)."""
    mnem, ops, _ = src
    return mnem in ("mv", "c.mv") and len(ops) == 2 and ops[1] == "ra"


def is_pc_relative(src, depth=3):
    """A value derived from `auipc rX,0` by add/addi: a computed jump into the same
    body (memset's `auipc t0,0; add a3,a3,t0; jr 10(a3)` and `jalr -88(a3)`)."""
    mnem, ops, sources = src
    if mnem == "auipc":
        return len(ops) == 2 and ops[1] == "0x0"
    if depth == 0 or mnem not in ("add", "c.add", "addi", "c.addi", "mv"):
        return False
    return any(is_pc_relative(sources[r], depth - 1) for r in ops[1:] if r in sources)


def scan(insns):
    """Own (non-transitive) reasons for one function's instruction list."""
    reasons = set()
    defs = {}  # register -> defining (mnemonic, operands)
    for mnem, ops in insns:
        if SYSTEM.match(mnem):
            reasons.add("system")
        if mnem in (".insn", ".short", ".word", "unimp", "c.unimp", ".byte"):
            reasons.add("unknown_insn")
        if mnem == "lui" and len(ops) == 2:
            value = int(ops[1], 0) << 12
            for delta in (-0x800, 0, 0x7ff):
                label = window((value + delta) & 0xFFFFFFFF)
                if label:
                    reasons.add("mmio")
        if mnem in ("jalr", "jr") and ops and ops[0] != "ra":
            target = re.match(r"^(?:(-?\w+)\()?(\w+)\)?$", ops[-1])
            src = defs.get(target.group(2)) if target else None
            allowed = src and (is_pc_relative(src) or
                               (mnem == "jr" and (is_table_load(src) or is_return_copy(src))))
            if not allowed:
                reasons.add("indirect_call")
        # Track the last definition of each destination register.
        if ops and mnem not in NO_DEST:
            # Keep the producers of the source registers as they were before this
            # instruction (`lw a4,0(a4)` overwrites its own base).
            sources = {}
            for op in ops[1:]:
                for reg in re.findall(r"\b([a-z][a-z0-9]+)\b", op):
                    if reg in defs:
                        sources[reg] = defs[reg]
            defs[ops[0]] = (mnem, ops, sources)
    return reasons


def classify(rom_functions, insns_by_addr):
    funcs = rom_functions["functions"]
    by_name = {}
    for f in funcs:
        by_name[f["name"]] = f
        for alias in f.get("aliases", []):
            by_name.setdefault(alias, f)
    addresses = sorted(insns_by_addr)
    import bisect
    own = {}
    for f in funcs:
        start = int(f["address"], 16)
        end = start + f["size"]
        lo = bisect.bisect_left(addresses, start)
        hi = bisect.bisect_left(addresses, end)
        body = [insns_by_addr[a] for a in addresses[lo:hi]]
        reasons = scan(body)
        if f["subsystem"] in HW_SUBSYSTEMS:
            reasons.add("hw_subsystem")
        if f.get("outgoing_table_slots"):
            reasons.add("indirect_call")
        own[f["name"]] = reasons
    # Fixed point: a function is executable only if all direct callees are.
    executable = {n for n, r in own.items() if not r}
    changed = True
    blocked = collections.defaultdict(set)
    while changed:
        changed = False
        for f in funcs:
            n = f["name"]
            if n not in executable:
                continue
            for callee in f.get("direct_callees", []):
                target = by_name.get(callee)
                cname = target["name"] if target else callee
                if cname not in executable:
                    executable.discard(n)
                    blocked[n].add(cname)
                    changed = True
                    break
    table = {}
    for f in funcs:
        n = f["name"]
        reasons = sorted(own[n]) + sorted(f"callee:{c}" for c in blocked.get(n, ()))
        table[n] = {
            "address": f["address"],
            "size": f["size"],
            "subsystem": f["subsystem"],
            "aliases": f.get("aliases", []),
            "executable": n in executable,
            "reasons": reasons,
            "direct_callees": f.get("direct_callees", []),
        }
    return table


def build():
    rom_functions = json.loads((HERE / "rom_functions.json").read_text())
    insns = disassemble(ROM_ELF)
    table = classify(rom_functions, insns)
    counts = collections.Counter()
    by_sub = collections.defaultdict(lambda: [0, 0])
    for entry in table.values():
        by_sub[entry["subsystem"]][0] += 1
        if entry["executable"]:
            by_sub[entry["subsystem"]][1] += 1
        for r in entry["reasons"]:
            counts[r.split(":")[0]] += 1
    return {
        "schema_version": 1,
        "rom_elf": ROM_ELF.name,
        "rom_elf_sha256": hashlib.sha256(ROM_ELF.read_bytes()).hexdigest(),
        "rom_functions_sha256": hashlib.sha256((HERE / "rom_functions.json").read_bytes()).hexdigest(),
        "generator": "tools/rom-survey/classify_rom_exec.py",
        "summary": {
            "functions": len(table),
            "executable": sum(e["executable"] for e in table.values()),
            "reason_counts": dict(sorted(counts.items())),
            "by_subsystem": {k: {"functions": v[0], "executable": v[1]} for k, v in sorted(by_sub.items())},
        },
        "functions": dict(sorted(table.items())),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    data = build()
    text = json.dumps(data, indent=1, sort_keys=False) + "\n"
    if args.check:
        if not OUT.exists() or OUT.read_text() != text:
            print("rom_exec.json is stale; rerun classify_rom_exec.py", file=sys.stderr)
            return 1
        return 0
    OUT.write_text(text)
    s = data["summary"]
    print(f"{s['executable']} of {s['functions']} ROM functions executable")
    for k, v in s["by_subsystem"].items():
        print(f"  {k:24} {v['executable']:4} / {v['functions']}")
    print("reasons:", s["reason_counts"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
