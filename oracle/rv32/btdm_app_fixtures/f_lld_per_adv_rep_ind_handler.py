# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_lld_per_adv_rep_ind_handler (llm_scan.o, libbtdm_app.a, wave57).

Kernel handler for LLD_PER_ADV_REP_IND: (msgid, ind). ind: [0] activity id, [1] rate,
[2] SID, +4 interval, +6 event counter, +8 ACAD event counter, [10]/[11] TX power,
[12] RSSI, [13] data status, [14] data length, +16 RX buffer, +20 data pointer,
[24] data offset, [25] ACAD length, [26] ACAD offset. On the first report of a pending
sync (state 14) it frees the create-sync command, reports Periodic Advertising Sync
Established and schedules the sync; for a synced activity (15) it reports the data in
247-byte fragments, resynchronises the event counter and parses ACAD (channel map
update, type 40; other types reported to the host when enabled).

Model (R = 0x427000, inside the wave57 big-BSS map): llm env at R (+8 activity table,
+45 + 10k peer-list flags, +200 s16 RSSI correction), four 68-byte activities at
R+0x100 (+0 pending command, +4 address, +12.. schedule element: +16 period, +20 last
counter; [41] ACAD type to report, +42 ACAD reporting (255 = off), [64] state, [65]
address type), payload and ACAD bytes at R+0x400, event buffers from r_ke_msg_alloc at
R+0x600 (one per allocation), co_rate_to_phy with the pinned ROM bytes (see
f_lld_adv_rep_ind_handler_hack.py) and llm_sync_cancel_cc_act_id (arena).
Observation: R..R+0xa00 compared; each event sent with r_ip_funcs_p[140] (256 B, the
largest allocation) and ACAD event to r_modules_funcs_p[224] (64 B) snapshotted, the
5-byte channel map handed to r_ip_funcs_p[312] (a1 points at a stack copy, `copy_bytes`
of 5 bytes) snapshotted; the coex hook's third argument recorded.
One direction is left open (+0x35c, in the counter resynchronisation).
Domain: ids 0..3, states 14/15/other, periods 6..0xffff (0 is retail's assertion,
labelled), lengths 0..255 with fragmentation, ACAD lists of well-formed and truncated
elements."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_lld_adv_rep_ind_handler_hack as A

ARENA = 0x400000
R = 0x427000
ENV, TABLE, DATA, EVT = R, R + 0x100, R + 0x400, R + 0x600
P_LLM_ENV, P_COEX_HOOKS, CANCEL_ID = 4660, 4620, 6736
COEX_TBL = 0x424000
CMD = 0x2800

EXTRA_COMPARE = ((R, 0xa00),)
CALLBACK_MEMORY = {"ip_slot_140": 256, "mod_slot_224": 64, "ip_slot_312": ((1, 5),)}
CALL_ARGS = {"coex_slot_0": 3}


def _case(base, aid=1, state=15, cancel=255, interval=0x40, counter=5, last=4, period=0x80,
          dlen=20, status=0, acad=b"", acad_type=0x16, acad_report=0, peer_flags=0,
          hooks=True, rets=None, pending=True):
    args, mem = base[0]
    arena = bytearray(mem)
    ind = bytearray(0x20)
    ind[0], ind[1], ind[2] = aid, 2, 0x0b
    ind[4:10] = pack("<HHH", interval, counter, 0x0102)
    ind[10], ind[11], ind[12], ind[13], ind[14] = 7, 0xfb, 0xc4, status, dlen
    ind[16:18] = pack("<H", 0x55)
    ind[20:24] = pack("<I", DATA)
    ind[24], ind[25], ind[26] = 3, len(acad), 0x80
    arena[CMD:CMD + 0x20] = ind
    arena[P_LLM_ENV:P_LLM_ENV + 4] = pack("<I", ENV)
    arena[P_COEX_HOOKS:P_COEX_HOOKS + 4] = pack("<I", COEX_TBL if hooks else 0)
    arena[CANCEL_ID] = cancel
    env = bytearray(((j * 3 + 1) & 0xff) for j in range(0x100))
    env[8:12] = pack("<I", TABLE)
    for k in range(12):
        env[45 + 10 * k] = peer_flags
    env[200:202] = pack("<h", -30)
    table = bytearray(((j * 7 + 2) & 0xff) for j in range(68 * 4))
    s = 68 * aid
    table[s:s + 4] = pack("<I", (R + 0x300 + 12) if pending else 0)
    table[s + 4:s + 10] = bytes([0x91, 0x92, 0x93, 0x94, 0x95, 0xd6])
    table[s + 16:s + 24] = pack("<II", period, last)
    table[s + 41] = acad_type
    table[s + 42:s + 44] = pack("<H", 255 if not acad_report else acad_report)
    table[s + 64], table[s + 65] = state, 1
    data = bytearray((j * 5 + 9) & 0xff for j in range(0x200))
    data[0x80:0x80 + len(acad)] = acad
    overlay = [(ENV, bytes(env)), (TABLE, bytes(table)), (DATA, bytes(data)),
               (EVT, bytes((0xe0 + j) & 0xff for j in range(0x400))), (A.RATE2PHY, A.ROM_RATE2PHY)]
    if hooks == "slot_null":
        overlay.append((COEX_TBL, bytes(4)))
    model = {"mod_slot_200": [EVT + 0x100 * k for k in range(4)], "ip_slot_1224": 3}
    model.update(rets or {})
    return (0x0f09, CMD + ARENA), case_memory(arena, overlay, model)


MAP = bytes([7, 40, 0xff, 0xff, 0x0f, 0xf0, 0x1f, 0x34, 0x12])          # channel map update
OTHER = bytes([4, 0x16, 0xaa, 0xbb, 0xcc])                             # other ACAD element
SCENARIOS = [
    dict(state=14),                                   # sync established, data reported
    dict(state=14, cancel=1),                         # cancel pending for this id: released
    dict(state=14, peer_flags=4),                     # peer in list: periodic list updated
    dict(state=14, peer_flags=4, rets={"ip_slot_1224": 12}),   # peer not found
    dict(state=14, hooks=False), dict(state=14, hooks="slot_null"),
    dict(state=14, interval=0, period=0),             # zero interval: retail asserts (labelled)
    dict(state=13),                                   # other state: just release
    dict(state=13, dlen=0),                           # other state, no data: nothing released
    dict(dlen=0),                                     # synced, empty report
    dict(dlen=247, status=1),                         # one full fragment, more pending
    dict(dlen=250, status=0),                         # two fragments
    dict(counter=5, last=4),                          # counter in sequence
    dict(counter=9, last=4),                          # counter jumped: resynchronise
    dict(counter=0x90, last=4),                       # counter beyond the period: ignored
    dict(acad=MAP),                                   # channel map update
    dict(acad=MAP + MAP),                             # second map ignored
    dict(acad=OTHER, acad_report=1, acad_type=0x16),  # reported ACAD element
    dict(acad=OTHER, acad_report=1, acad_type=0x17),  # type not requested
    dict(acad=OTHER, acad_report=0),                  # reporting off
    dict(acad=bytes([9, 0x16, 1, 2]), acad_report=1),  # truncated element: not reported
    dict(acad=OTHER + MAP, acad_report=1),            # mixed list
    dict(dlen=0, acad=OTHER, acad_report=1),          # only ACAD
    dict(acad=OTHER, acad_report=0x0203),             # reporting to another destination
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
