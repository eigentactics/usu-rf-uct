# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_lld_per_adv_rx_end_ind_handler_hack (llm_scan.o, libbtdm_app.a, wave57).

Bug C6-7 (coord-6, #1399): the periodic-advertiser-list update on the synced path.

Retail (pinned libbtdm_app.a 2c503e2f..., .text.f_lld_per_adv_rx_end_ind_handler_hack):

    5e: lw   a5,1224(a5)        ; r_ip_funcs_p[306] lookup(key, addr_type) -> index
    62: jalr a5
    64: li   a4,11 ; bltu a4,a0,a0   ; index <= 11
    76: lbu  a4,45(a5) ; andi a4,a4,4 ; beqz   ; env[45 + 10*index] & 4
    7e: lw   a4,8(a3)                ; activity table
    80: lhu  a5,42(a5)               ; mask = env[42 + 10*index]
    86: lbu  a3,40(a4)               ; a3 = activity[40] (the SID, raw byte)
    8a: sra  a5,a5,a3 ; andi a5,a5,1 ; beqz
    96: mv   a2,s4 ; mv a1,s5
    9a: lw   a5,600(a5)              ; r_ip_funcs_p[150] = r_lld_per_adv_list_add
    9e: jalr a5                      ; (index, key, addr_type, sid)

r_lld_per_adv_list_add (lld.o) keeps a3 in s7 and sets bit (1 << sid) in the halfword
p_lld_env[188 + 2*index] (+0x12a: li a4,1; sll a4,a4,s7; ... sh a5,188(s4)), so the fourth
argument selects which SID bit of the list entry is set.

The searched cases never take the 0x90 -> 0x92 edge (the list update). These cases do: a
synced activity (state 15 or 16) whose lookup returns a list entry with flag 4 set and the
activity's SID bit set in that entry's mask. The SID (5, 0x0b) is in domain (4 bits) and its
low five bits differ from those of p_llm_env (R, a multiple of 32), which the pre-fix C left
in a3 at the call. The slot's observer records a0..a3 (btdm_live_args.json ip_slot_600), so
retail's (.., 5) and the old C's (.., R) differ.

Model (R = 0x427000, as f_lld_per_adv_rep_ind_handler.py): llm env at R (+8 activity table,
+42 + 10k mask, +45 + 10k flags), four 68-byte activities at R+0x100 ([40] SID, +42
destination task (255 = none), [64] state, [65] address type), event buffers from
r_ke_msg_alloc at R+0x600. No observation is added (no EXTRA_COMPARE, CALLBACK_MEMORY or
CALL_ARGS), so the earlier cases' observations are unchanged; the family's slot records
already carry a0..a3."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
ENV, TABLE, EVT = R, R + 0x100, R + 0x600
P_LLM_ENV, CANCEL_ID = 4660, 6736
CMD = 0x2800


def _case(base, aid=1, state=15, sid=5, index=3, mask=None, flags=4):
    args, mem = base[0]
    arena = bytearray(mem)
    ind = bytearray(0x10)
    ind[0], ind[1] = aid, 0
    arena[CMD:CMD + len(ind)] = ind
    arena[P_LLM_ENV:P_LLM_ENV + 4] = pack("<I", ENV)
    arena[CANCEL_ID] = 255
    env = bytearray(((j * 3 + 1) & 0xff) for j in range(0x100))
    env[8:12] = pack("<I", TABLE)
    for k in range(12):
        env[45 + 10 * k] = 0
        env[42 + 10 * k:44 + 10 * k] = pack("<H", 0)
    env[45 + 10 * index] = flags
    env[42 + 10 * index:44 + 10 * index] = pack("<H", (1 << sid) if mask is None else mask)
    table = bytearray(((j * 7 + 2) & 0xff) for j in range(68 * 4))
    s = 68 * aid
    table[s:s + 4] = pack("<I", 0)
    table[s + 4:s + 10] = bytes([0x91, 0x92, 0x93, 0x94, 0x95, 0xd6])
    table[s + 40] = sid
    table[s + 42:s + 44] = pack("<H", 255)
    table[s + 64], table[s + 65] = state, 1
    overlay = [(ENV, bytes(env)), (TABLE, bytes(table)),
               (EVT, bytes((0xe0 + j) & 0xff for j in range(0x400)))]
    model = {"mod_slot_200": [EVT + 0x100 * k for k in range(4)], "ip_slot_1224": index}
    return (0x0f05, CMD + ARENA), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(state=15, sid=5),                 # synced: list entry updated with SID 5, report sent
    dict(state=16, sid=0x0b, index=0),     # terminating: SID 11 on entry 0, then completion
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
