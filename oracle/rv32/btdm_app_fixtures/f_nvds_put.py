# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_nvds_put (nvds.o, libbtdm_app.a, wave57; arity-crossarchive-01 btdm lead).

(tag, length, buf): stores an NVDS tag. Retail (+0x0..+0x18c): with NVDS enabled
(sdk_cfg_priv_opts+8) it walks the stored tags with r_modules_funcs_p[608/4]
(r_nvds_walk_tag(cursor, &hdr, &cursor): hdr = {tag, status, length} on the stack at sp+8,
the next cursor at sp+12; non-zero at the end of the list). A valid tag ((status & 5) == 4)
equal to `tag`: status bit 1 clear returns 5 (read-only); otherwise its data is read through
nvds_env's read function (env+0: (cursor+3, stored length, sp+16)), and the same length and
bytes (memcmp(buf, sp+16, length)) return 0 without a write; any difference invalidates it
(env+4 write of the status byte) and the walk continues. Other tags only add to the used
space. At the end: if cursor + 6 + length fits below nvds_env+16 (the area size) the data and
then the header are written through env+4 and 0 is returned; else a 0x800 purge buffer is
allocated (r_osi_funcs_p[120/4]): NULL returns 3, otherwise the purge path runs.
The generic cases passed a buffer address as length, and the walk never produced a header,
so only the first and the purge checks were reached.
Model: nvds_env (wave57 LAYOUT .bss.nvds_env, arena + 0x12a00) with its read/write function
pointers set to the stubs coex_slot_0 / coex_slot_4 and its size; the stored tags as a table
at R = 0x427000 (marker, then per entry cursor, tag, status, length; data at R+0x100 + 0x20 k).
CALLBACK_EFFECTS model r_nvds_walk_tag (header and next cursor from the table) and the read
function (the stored bytes into the caller's buffer). They act only when the marker is present,
so the generic and searched cases (no marker) are unchanged.
Observation: the return value, the calls (writes with their arguments) and R..R+0x200.
Domain: lengths 1..16 (tags as the controller stores them), 0..3 stored tags, matching and
non-matching data, read-only and invalid entries, an area that fits or does not."""
from struct import pack, unpack_from

from btdm_app_fixtures import case_memory

ARENA = 0x400000
BUF = ARENA + 0x2800
ENV = ARENA + 0x12a00
R = 0x427000
MARK = 0x4e564453
TABLE, DATA = R + 0x10, R + 0x100
EXTRA_COMPARE = ((R, 0x200),)


def _marked(cpu):
    return unpack_from("<I", bytes(cpu.mem_read(R, 4)))[0] == MARK


def _entries(cpu):
    raw = bytes(cpu.mem_read(TABLE, 0x80))
    n = raw[0]
    return [unpack_from("<IBBBx", raw, 4 + 8 * k) for k in range(n)]


def _walk(machine, cpu, rv, n, regs):
    if not _marked(cpu):
        return
    entries = _entries(cpu)
    if n < len(entries):
        cursor, tag, status, length = entries[n]
        cpu.mem_write(regs[1], bytes([tag, status, length]))
        nxt = entries[n + 1][0] if n + 1 < len(entries) else cursor + 3 + length
        cpu.mem_write(regs[2], pack("<I", nxt))


def _read(machine, cpu, rv, n, regs):
    if not _marked(cpu):
        return
    for k, (cursor, tag, status, length) in enumerate(_entries(cpu)):
        if cursor + 3 == regs[0]:
            cpu.mem_write(regs[2], bytes(cpu.mem_read(DATA + 0x20 * k, min(regs[1], 0x20))))
            return


CALLBACK_EFFECTS = {"mod_slot_608": _walk, "coex_slot_0": _read}

def _case(base, tag, data, stored=(), size=0x400, alloc=True):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[BUF - ARENA:BUF - ARENA + 0x20] = (data + bytes(0x20))[:0x20]
    table = bytearray(0x80)
    table[0] = len(stored)
    blob = bytearray(0x100)
    cursor = 0x10
    for k, (t, status, sdata) in enumerate(stored):
        table[4 + 8 * k:12 + 8 * k] = pack("<IBBBx", cursor, t, status, len(sdata))
        blob[0x20 * k:0x20 * k + len(sdata)] = sdata
        cursor += 3 + len(sdata)
    from wave57_callbacks import ADDR_MAP
    env = pack("<IIIII", ADDR_MAP["coex_slot_0"], ADDR_MAP["coex_slot_4"], 0, 0, size)
    overlay = [(R, pack("<I", MARK) + bytes(12)), (TABLE, bytes(table)), (DATA, bytes(blob)), (ENV, env)]
    rets = {"mod_slot_608": [0] * len(stored) + [1], "osi_slot_120": (R + 0x180) if alloc else 0}
    return (tag, len(data), BUF), case_memory(arena, overlay, rets)


D = bytes(range(0x30, 0x38))
VALID, RO, DELETED = 0x06, 0x04, 0x07
SCENARIOS = [
    dict(tag=1, data=D),                                         # empty area: write
    dict(tag=1, data=D, size=0x10, alloc=False),                 # no room, purge buffer NULL -> 3
    dict(tag=1, data=D, size=0x10),                              # no room: purge
    dict(tag=1, data=D, stored=[(1, VALID, D)]),                 # same data: nothing written
    dict(tag=1, data=D, stored=[(1, VALID, D[:7] + b"\0")]),     # different data: invalidate, write
    dict(tag=1, data=D, stored=[(1, VALID, D[:4])]),             # different length
    dict(tag=1, data=D, stored=[(1, RO, D)]),                    # read-only tag -> 5
    dict(tag=1, data=D, stored=[(2, VALID, D[:3]), (1, VALID, D)]),
    dict(tag=1, data=D, stored=[(2, VALID, D[:3]), (3, VALID, D[:5])]),
    dict(tag=1, data=D, stored=[(1, DELETED, D), (1, VALID, D)]),
    dict(tag=4, data=D[:1], stored=[(4, VALID, b"\x01")]),
    dict(tag=4, data=D[:2], stored=[(2, VALID, D)], size=0x18),  # other tags fill the area
    dict(tag=9, data=bytes(16), stored=[(9, VALID, bytes(15) + b"\x01")]),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
