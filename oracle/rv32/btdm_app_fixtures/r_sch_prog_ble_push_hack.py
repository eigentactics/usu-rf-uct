# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callee model: r_sch_prog_ble_push_hack (sch_prog.o .iram1.12, libbtdm_app.a, wave56).

The clock r_modules_funcs_p[708] returns the coarse and fine words in a0:a1: retail
keeps both after the call (+0x17e `jalr a5`, +0x184 `sw a0,24(sp)`, +0x186
`sw a1,28(sp)`, +0x188 `mv a3,a0`, +0x18a `addi a4,a1,350`), normalises the fine word
in the loop at +0x194/+0x278, compares it with the event's target fine (+0x1b6) and
prints it as BLE_ERR's fourth argument (+0x208 `lw a4,12(sp)`). The family stub sets
only a0, so a1 was whatever the caller left there, which differs between the retail and
C images (retail 356 vs C 312 in case 16 once the format text was compared,
bt-classes). The model is r_sch_arb_insert.py's: (100, 0) unless a case names
"w55_now".

The hand cases put the event (arg0) at arena +0x2800 as the searched cases do: +4/+8
the target coarse and fine, +20 priority, +23 the upper control byte, +24 duration,
+25 zero (the body returns at once otherwise), +26..+30 the flags (all zero here);
sch_prog_env (LAYOUT 0x413000) +0x101 the entry index; the log level (0x411400).
They cover the target behind the clock (BLE_ERR printed, or not at log levels 0 and
0x80000000), equal coarse words with the target fine below and above the clock's, the
fine-normalisation loop once and twice, and the 28-bit wrap.
Domain: coarse clocks below 2^28, raw fine words 0..1249 (the loop subtracts 625).
"""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures.r_sch_arb_insert import _clock

CALLBACK_EFFECTS = {"mod_slot_708": _clock}

ARENA = 0x400000
EVENT = 0x2800
SCH_PROG_ENV = ARENA + 77824
LOG = ARENA + 70656


def _case(base, now=(100, 0), target=(105, 0), log=1, index=3, arg1=1):
    args, mem = base[0]
    arena = bytearray(bytes(mem))
    ev = bytearray(0x20)
    ev[4:12] = pack("<II", *target)
    ev[20], ev[23], ev[24] = 9, 0x12, 4
    arena[EVENT:EVENT + 0x20] = ev
    env = bytearray(0x110)
    env[0x101] = index
    overlay = [(SCH_PROG_ENV, bytes(env)), (LOG, pack("<I", log & 0xffffffff))]
    return (ARENA + EVENT, arg1), case_memory(arena, overlay, {"w55_now": now})


SCENARIOS = [
    dict(),                                          # target ahead: programmed
    dict(now=(200, 0), target=(100, 0)),             # target behind: BLE_ERR
    dict(now=(200, 0), target=(100, 0), log=0),      # ... not printed
    dict(now=(200, 0), target=(100, 0), log=-1),     # ... not printed (level >= 2^31)
    dict(now=(100, 300), target=(101, 10)),          # fine 650 -> 101/25; 10 < 25: late
    dict(now=(100, 300), target=(101, 30)),          # 30 >= 25: programmed
    dict(now=(100, 0), target=(100, 200)),           # equal coarse, 200 < 350: late
    dict(now=(100, 0), target=(100, 400), index=15),
    dict(now=(0x0fffffff, 1000), target=(1, 50)),    # loop twice across the wrap: late
    dict(now=(0x0fffffff, 1000), target=(1, 200), arg1=0),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
