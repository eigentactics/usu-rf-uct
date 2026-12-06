#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Faults on both engines: the same class for the same condition, and a usable machine afterwards.

The S3 harness reduces a fault message to a class (uxt_test.fault_class, its machine.fault_class)
and requires both engines to give the same class.  Each row here makes one fault on one machine
per engine, the same machine for the whole table; after every fault a plain probe must still run
and return its value, which is what the harness needs when it moves on to the next case.

A row whose classes are expected to differ says why; those are the conditions where one engine
runs an instruction the other has no model for, and a harness blocks on them by design.

PS is the one register this test resets itself between rows: on both engines a body that clears
PS.WOE and faults leaves it clear, and the harness interface has no PS to set it back with.
"""
from uxt_test import *

UNMAPPED = 0x20000000
WORD = 0xA1B2C3D4
ROWS = [   # (what, probe, arguments, unaligned policy, class both engines must give or (xtemu, unicorn, why))
    ("ill", "f_ill", [], "silicon", "IllegalInstruction"),
    ("break", "f_break", [], "silicon", "break"),
    ("integer divide by zero", "f_divide", [7, 0], "silicon", "IntegerDivideByZero"),
    ("load from unmapped memory", "p_l32i", [UNMAPPED], "silicon", "load from unmapped #"),
    ("store to unmapped memory", "p_s32i", [UNMAPPED, 1], "silicon", "store to unmapped #"),
    ("fetch from unmapped memory", "f_jump", [UNMAPPED], "silicon", "InstrFetchProhibited"),
    ("unaligned load outside DRAM", "p_l32i", [OUTSIDE + 1], "silicon", "LoadStoreAlignment"),
    ("unaligned load in DRAM, policy 'fault'", "p_l32i", [DATA + 1], "fault", "LoadStoreAlignment"),
    ("unaligned FP store outside DRAM", "p_ssi", [OUTSIDE + 2, 1], "silicon", "LoadStoreAlignment"),
    ("16-bit load from IRAM", "p_l16ui", [IRAM_DATA], "silicon", "LoadStoreError"),
    ("8-bit load from IRAM", "p_l8ui", [IRAM_DATA + 3], "silicon", "LoadStoreError"),
    ("store to IRAM", "p_s32i", [IRAM_DATA, 1], "silicon", "StoreProhibited"),
    ("instruction bound", "f_loop", [], "silicon", "instruction bound reached"),
    ("retw with a call0-style return address", "f_retw_call0", [], "silicon", "retw with a0=#"),
    ("retw with PS.WOE clear", "f_woe", [0, 0], "silicon", "retw with PS.WOE clear or PS.EXCM set"),
    ("entry with PS.WOE clear", "f_woe", [0, 1], "silicon", "entry with PS.WOE clear or PS.EXCM set"),
    ("entry with a stack pointer register above a3", "f_entry_as", [], "silicon", "entry with as > a3"),
    ("window underflow that cannot reload the caller", "f_underflow", [], "silicon", "window underflow"),
    ("window overflow that cannot spill a frame", "f_overflow", [5], "silicon", "store to unmapped #"),
    ("a divide helper's result read as a value", "f_helper", [0x40000000], "silicon",
     "f1 holds the result of div0.s, a divide/square-root helper whose value is not modelled outside the libgcc sequences; read"),
    ("divn.s outside the libgcc sequences", "f_divn", [0x40000000], "silicon", "divn.s"),
    ("const.s with a reserved immediate", "f_const", [], "silicon", "const.s with reserved immediate #"),
    ("an ESP32-S3 PIE instruction (neither engine models them)", "f_pie", [], "silicon", None),
    ("s32c1i", "f_s32c1i", [DATA, 5], "silicon",
     ("unmodelled instruction 32e200", "LoadStoreError",
      "xtemu has no model for s32c1i; the Unicorn engine has QEMU's, which refuses it under the reset ATOMCTL; not measured")),
]


def main():
    elf = probes()
    xts = {engine: machine(engine, elf) for engine in ENGINES}
    agreed = usable = 0
    for what, probe, args, policy, expect in ROWS:
        classes, after = {}, {}
        for engine, xt in xts.items():
            xt.ps = 0x40020                  # a probe may leave PS changed (f_woe does); the harness's reset has no PS
            xt.unaligned = policy
            xt.mem_write(DATA, WORD.to_bytes(4, "little"))
            try:
                value = rt.call(xt, elf.symbols[probe][0], args, count=20000)
                classes[engine] = None
            except xtemu.XtFault as fault:
                classes[engine] = fault_class(str(fault))
            xt.unaligned = "silicon"
            xt.ps = 0x40020
            after[engine] = outcome(xt, elf, "p_l32i", [DATA])
        ok_after = all(result == ("value", WORD) for result in after.values())
        usable += ok_after
        if isinstance(expect, tuple):
            want_x, want_u, why = expect
            ok = (classes["xtemu"], classes["unicorn"]) == (want_x, want_u)
            agreed += ok
            check(ok and ok_after, f"{what}: classes differ as expected: xtemu {classes['xtemu']!r}, unicorn "
                                   f"{'no fault' if classes['unicorn'] is None else repr(classes['unicorn'])} ({why})")
        else:
            ok = classes["xtemu"] == classes["unicorn"] and classes["xtemu"] is not None and expect in (None, classes["xtemu"])
            agreed += ok
            check(ok and ok_after, f"{what}: both engines fault with class {classes['unicorn']!r}"
                  + ("" if ok else f"; xtemu {classes['xtemu']!r}, expected {expect!r}")
                  + ("" if ok_after else f"; the next run on the same machine: {after}"))
    check(agreed == len(ROWS) and usable == len(ROWS),
          f"{len(ROWS)} fault conditions: {agreed} with the expected class on both engines; after {usable} of them the same machine "
          f"runs the next probe correctly on both engines")
    finish()


if __name__ == "__main__":
    main()
