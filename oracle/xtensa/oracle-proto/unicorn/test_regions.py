#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Unaligned and instruction-bus data accesses on the Unicorn engine, against xtemu and the board.

 1. Every load and store instruction (integer and FP, 17 probes) at offsets 0..3 from a base in
    internal DRAM, at both edges of the DRAM range, in RAM outside it, in the peripheral window
    and in the instruction-bus RAM, under each policy xtemu has (fault, mask, silicon): the
    result or fault class, the bytes left in memory and the unaligned-access log must be the
    same on both engines.
 2. The stages a board ran (silicon/main/main.c stages 6..19, results/silicon/s2-run4-vs-xtemu.txt
    or a capture log given as an argument): under the silicon policy both engines must give the
    value, the memory bytes or the exception the chip gave.

Usage: test_regions.py [CAPTURE.log]
"""
import re, sys
from pathlib import Path
from uxt_test import *

PATTERN = bytes(range(0x10, 0x30))
MMIO = 0x60008000
BELOW_DRAM = xtemu.DRAM_LO - 0x1000
# probe -> (bytes accessed, arguments after the address); the last value argument is what a store writes
LOADS = {"p_l32i": (4, ()), "p_l32i_n": (4, ()), "p_l16ui": (2, ()), "p_l16si": (2, ()), "p_l8ui": (1, ()),
         "p_lsi": (4, ()), "p_lsx": (4, (0,)), "p_lsip": (4, ()), "p_lsxp": (4, (12,))}
STORES = {"p_s32i": (4, (0xAABBCCDD,)), "p_s32i_n": (4, (0xAABBCCDD,)), "p_s16i": (2, (0xEEFF,)), "p_s8i": (1, (0x77,)),
          "p_ssi": (4, (0xAABBCCDD,)), "p_ssx": (4, (0, 0xAABBCCDD)), "p_ssip": (4, (0xAABBCCDD,)), "p_ssxp": (4, (12, 0xAABBCCDD))}


def machines(elf):
    made = {}
    for engine in ENGINES:
        xt = made[engine] = machine(engine, elf, trace_all=False)
        xt.mem_map(MMIO, 0x1000)
        xt.mem_map(BELOW_DRAM, 0x2000)          # the page below internal DRAM and its first page
    return made


def cell(xt, elf, probe, args, window):
    """One access: outcome, the bytes around it afterwards, and what the unaligned log recorded."""
    xt.mem_write(window, PATTERN)
    xt.unaligned_log = []
    result = outcome(xt, elf, probe, args)
    return result, xt.mem_read(window, len(PATTERN)).hex(), tuple((address, size) for _pc, address, size in xt.unaligned_log)


def sweep(elf):
    xts = machines(elf)
    # region -> (base of the accesses, start of the 32 pattern bytes around them)
    bases = {"internal DRAM": (DATA + 0x100, DATA + 0xF8), "DRAM, last bytes": (xtemu.DRAM_HI - 8, xtemu.DRAM_HI - 32),
             "just below DRAM": (xtemu.DRAM_LO - 4, xtemu.DRAM_LO - 16), "DRAM, first bytes": (xtemu.DRAM_LO, xtemu.DRAM_LO),
             "RAM outside DRAM": (OUTSIDE + 0x100, OUTSIDE + 0xF8), "peripheral window": (MMIO + 0x100, MMIO + 0xF8),
             "instruction-bus RAM": (IRAM_DATA + 0x100, IRAM_DATA + 0xF8)}
    total = same = 0
    per_policy = {}
    for policy in ("fault", "mask", "silicon"):
        for xt in xts.values():
            xt.unaligned = policy
        kinds = {}
        for region, (base, window) in bases.items():
            for probe, (size, extra) in {**LOADS, **STORES}.items():
                for offset in range(8):
                    got = {engine: cell(xt, elf, probe, [base + offset, *extra], window) for engine, xt in xts.items()}
                    total += 1
                    ok = got["xtemu"] == got["unicorn"]
                    same += ok
                    kind = got["unicorn"][0][1] if got["unicorn"][0][0] == "fault" else "completes"
                    kinds[kind] = kinds.get(kind, 0) + 1
                    if not ok:
                        check(False, f"{policy} {region} {probe} +{offset}: xtemu {got['xtemu']} unicorn {got['unicorn']}")
        per_policy[policy] = kinds
    check(same == total, f"policy sweep: {same} of {total} accesses identical on both engines "
          f"(result or fault class, memory bytes, unaligned log); {len(LOADS) + len(STORES)} instructions x 8 offsets x {len(bases)} regions x 3 policies")
    for policy, kinds in per_policy.items():
        print(f"      {policy}: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
    # the region policy must actually differ from the other two, in both directions
    check(per_policy["silicon"]["completes"] > per_policy["fault"]["completes"]
          and per_policy["silicon"].get("LoadStoreAlignment", 0) > per_policy["mask"].get("LoadStoreAlignment", 0),
          "the silicon policy completes accesses that 'fault' refuses and refuses accesses that 'mask' completes")


def harness_access(elf):
    """load() and store(), which harness code calls on the machine: xtemu applies the same policy to
    them as to an instruction and logs them; the adapter has to do the same."""
    xts = machines(elf)
    total = same = 0
    for policy in ("fault", "mask", "silicon"):
        for xt in xts.values():
            xt.unaligned = policy
        for base in (DATA + 0x100, xtemu.DRAM_HI - 8, OUTSIDE + 0x100, MMIO + 0x100, IRAM_DATA + 0x100, 0x20000000):
            for size in (1, 2, 4):
                for offset in range(4):
                    got = {}
                    for engine, xt in xts.items():
                        if base != 0x20000000:
                            xt.mem_write(base, PATTERN[:8])
                        xt.unaligned_log = []
                        row = []
                        for access in (lambda: xt.load(base + offset, size, hooked=False),
                                       lambda: xt.store(base + offset, size, 0xA1B2C3D4, hooked=False)):
                            try:
                                row.append(access())
                            except xtemu.XtFault as fault:
                                row.append(fault_class(str(fault)))
                        memory = xt.mem_read(base, 8).hex() if base != 0x20000000 else None
                        got[engine] = (row, memory, [(a, s) for _pc, a, s in xt.unaligned_log])
                    total += 1
                    same += got["xtemu"] == got["unicorn"]
                    if got["xtemu"] != got["unicorn"]:
                        check(False, f"{policy} load/store {size} bytes at {base + offset:#x}: xtemu {got['xtemu']} unicorn {got['unicorn']}")
    check(same == total, f"harness load() and store(): {same} of {total} accesses identical on both engines (value or fault class, "
                         f"memory, unaligned log) over 6 regions x 3 sizes x 4 offsets x 3 policies")


STAGES = {   # stage -> (probe, region, offset, extra args)
    6: ("p_l32i", "dram", 1, ()), 7: ("p_l32i", "dram", 2, ()), 8: ("p_l16ui", "dram", 1, ()), 9: ("p_l16si", "dram", 3, ()),
    10: ("p_s32i", "dram", 2, (0xAABBCCDD,)), 11: ("p_s16i", "dram", 1, (0xEEFF,)), 12: ("p_l32i", "dram", 4, ()),
    13: ("p_l32i", "iram", 0, ()), 14: ("p_l32i", "iram", 1, ()), 15: ("p_l32i", "iram", 2, ()), 16: ("p_l16ui", "iram", 0, ()),
    17: ("p_l16ui", "iram", 1, ()), 18: ("p_l16si", "iram", 2, ()), 19: ("p_l8ui", "iram", 3, ()),
}


def silicon_stages(path):
    """stage -> ("value", int) | ("ubuf", hex) | ("fault", class), from the board's serial output."""
    found, current = {}, None
    for line in Path(path).read_text(errors="replace").splitlines():
        line = line.strip()
        if m := re.match(r"XV-STAGE (\d+) value ([0-9a-f]{8})$", line):
            found[int(m.group(1))] = ("value", int(m.group(2), 16))
        elif m := re.match(r"XV-STAGE (\d+) ubuf((?: [0-9a-f]{2}){16})$", line):
            found[int(m.group(1))] = ("ubuf", m.group(2).replace(" ", ""))
        elif m := re.match(r"XV-STAGE (\d+) (?!returned)", line):
            current = int(m.group(1))
        elif (m := re.match(r"Guru Meditation Error: Core\s+\d+ panic'ed \((\w+)\)", line)) and current is not None:
            found.setdefault(current, ("fault", m.group(1)))
    return found


def stages(elf, path):
    measured = silicon_stages(path)
    xts = machines(elf)
    ok_count = 0
    for stage, (probe, region, offset, extra) in STAGES.items():
        base = DATA + 0x200 if region == "dram" else IRAM_DATA + 0x200
        want = measured.get(stage)
        row = []
        for engine, xt in xts.items():
            xt.unaligned = "silicon"
            xt.mem_write(base, bytes(range(0x10, 0x20)))
            kind, value = outcome(xt, elf, probe, [base + offset, *extra])
            got = ("fault", value) if kind == "fault" else ("ubuf", xt.mem_read(base, 16).hex()) if extra else ("value", value)
            row.append(got == want)
        ok_count += all(row) and want is not None
        if not all(row) or want is None:
            check(False, f"stage {stage} ({probe} {region} +{offset}): silicon {want}; xtemu, unicorn equal to it: {row}")
    check(ok_count == len(STAGES), f"measured stages 6..19 ({path.name}): {ok_count} of {len(STAGES)} reproduced by both engines "
          f"under the silicon policy (DRAM: the bytes at the address; IRAM: LoadStoreAlignment / LoadStoreError)")


def main():
    elf = probes()
    default = HERE.parent / "results/silicon/s2-run4-vs-xtemu.txt"
    sweep(elf)
    harness_access(elf)
    stages(elf, Path(sys.argv[1]) if len(sys.argv) > 1 else default)
    # IRAM holds code and literals: an aligned 32-bit load there is what l32r does all the time
    got = {engine: outcome(machine(engine, elf), elf, "p_l32r", []) for engine in ENGINES}
    check(got["xtemu"] == got["unicorn"] == ("value", 0xC0DE1234), f"l32r of a literal in IRAM: {got}")
    finish()


if __name__ == "__main__":
    main()
