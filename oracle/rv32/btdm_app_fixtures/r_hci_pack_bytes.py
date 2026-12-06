# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_hci_pack_bytes (hci_msg.o, libbtdm_app.a, wave57; arity-crossarchive-01 btdm lead).

(pp_in, pp_out, p_in_end, p_out_end, len): copies len bytes from *pp_in to *pp_out and
advances both cursors. Retail (+0x10..+0x48): if *pp_in + len > p_in_end (bltu a2,a5) it
returns 1 and moves nothing; else if p_out_end is NULL (beqz a3) it only advances the
cursors (a length pass) and returns 0; else it memcpy's len bytes and returns 2 when
*pp_out + len > p_out_end (sltu, then slli 1), 0 otherwise, and advances both cursors.
The generic cases pass buffer addresses as p_in_end and len (the family's six-buffer rule),
so the input check always fails one way. Model: the cursors at bufs[0]/bufs[1] point at
bufs[4] (input bytes) and bufs[5] (output); p_in_end and p_out_end are offsets from them.
Observation: the arena (both cursor words and the output buffer).
Domain: len 0..32; input end before, at and past *pp_in + len; output end NULL, exact and
short (retail still copies and reports 2)."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
BUFS = [ARENA + 0x2800 + i * 0x180 for i in range(6)]
SRC, DST = BUFS[4], BUFS[5]


def _case(base, length, in_room, out_room):
    args, mem = base[0]
    arena = bytearray(mem)
    for addr, word in ((BUFS[0], SRC), (BUFS[1], DST)):
        arena[addr - ARENA:addr - ARENA + 4] = pack("<I", word)
    arena[SRC - ARENA:SRC - ARENA + 0x40] = bytes(range(0x40, 0x80))
    arena[DST - ARENA:DST - ARENA + 0x40] = bytes([0xee]) * 0x40
    out_end = 0 if out_room is None else DST + out_room
    return (BUFS[0], BUFS[1], SRC + in_room, out_end, length), case_memory(arena)


SCENARIOS = [
    (8, 8, 8), (8, 16, 32), (8, 7, 8), (1, 0, 4), (0, 0, 0), (16, 16, None), (16, 15, None),
    (12, 12, 11), (12, 32, 4), (32, 32, 32), (4, 4, 3), (2, 64, None),
]


def cases(base):
    for length, in_room, out_room in SCENARIOS:
        yield _case(base, length, in_room, out_room)
