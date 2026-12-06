# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callee model: ble_debug_controller_snap (lld_debug_snap.o, libbtdm_app.a, wave57).

The body prints the controller state; its last section (+0x394..+0x944) walks the
connection control-packet statistics block that r_ip_funcs_p[583] returns. That slot
is r_lld_con_cntl_pkt_info_get (ip_funcs.o r_ip_funcs_ro +0x91c), which reads no
argument and returns the address of the static 84-byte lld_con_cntl_pkt_info:

    lui a0,%hi(.LANCHOR1); mv a0,a0; ret        (lld_con.o .iram1.3)

The family stub returned the RET_SLOT word instead, 0xffff in the searched cases, so
the block lay in the code image and the printed counters were retail and C
instruction bytes (they differ by layout). The model returns a fixed 84-byte block
at 0x427000 (outside the arena, filled the same way for both images) for every
case.
Hand cases: one activity (config [13] = 1; r_plf_funcs_p[14] returns ENV_BUF) whose CS
word (exchange memory 0x3fcb0000, r_plf_funcs_p[47]'s stub base) has kind 28, 29, 30
(retail's switch table, .rodata entries 26..28 -> .L19 +0x8c2: " X%d"), 31 and 1
(-> .L18 +0x8d6: " ?%d %x" with the kind in a2) and 7 (table entry 5 -> .L18).
Statistics cases: config [13] = 4 activities, all with CS kind 0 (the first loop skips
them), links 0..3 present in lld_con_env (LAYOUT 0x412000), g_event_empty (LAYOUT
0x410c00) clear except where a case sets it; the block's
per-link fields zero or set one at a time, so each skip test of +0x8f0..+0x906 and the
">E" header test (+0x908) go both ways: +40 + 2i halfword, +4i byte, +61 + 2i byte
(+21 from the halfword pointer), g_event_empty[i]."""
from btdm_app_fixtures import case_memory

ENV_BUF = 0x425000
EM = 0x3fcb0000
LLD_CON_ENV = 0x412000
EVENT_EMPTY = 0x410c00

STATS = 0x427000


def _cntl_pkt_info(machine, cpu, rv, n, regs):
    cpu.reg_write(rv.UC_RISCV_REG_A0, STATS)


CALLBACK_EFFECTS = {"ip_slot_2332": _cntl_pkt_info}


def _stats(link_fields):
    block = bytearray(0x80)
    for i, (word, byte, flag) in enumerate(link_fields):
        block[40 + 2 * i:42 + 2 * i] = word.to_bytes(2, "little")
        block[4 * i] = byte
        block[61 + 2 * i] = flag
    return bytes(block)


STATS_CASES = [
    [],                                               # every link skipped (or empty-only)
    [(5, 0, 0)],                                      # link 0: halfword only
    [(0, 3, 0), (0, 0, 2)],                           # byte only, then the +21 byte only
    [(1, 1, 1), (2, 0, 0), (0, 4, 0)],                # several printed lines after ">E"
]


def cases(base):
    args, mem = base[0]
    for kind in (28, 29, 30, 31, 1, 7):
        yield args, case_memory(mem, [(ENV_BUF + 13, bytes([1])), (EM, bytes([kind, 0]))])
    for fields, empty in [(f, b"") for f in STATS_CASES] + [([], b"\0\0\1\0")]:
        overlay = [(ENV_BUF + 13, bytes([4])), (EM, bytes(4 * 90)),
                   (LLD_CON_ENV, (0x427100).to_bytes(4, "little") * 4),
                   (EVENT_EMPTY, empty.ljust(4, b"\0")), (STATS, _stats(fields))]
        yield args, case_memory(mem, overlay)
