# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: llm_util_check_mesh_adv_report_list (llm_scan.o, libbtdm_app.a, wave57).

(report, length): the mesh duplicate filter. Keys are built from report bytes 2, 4..10;
a key pair already in the list means duplicate (1); otherwise it is recorded in a new
or recycled 12-byte entry and the report passes (0).
Model (R = 0x427000): the duplicate-scan configuration r_ip_funcs_p[2340] returns
(r_llm_le_scan_duplicate_opt_get, see Bug #60) at R: +12 u16 list limit, +16 list
head, +20 oldest entry; list entries at R+0x40 + 0x10 k (+0 next, +4 key1, +8 key2);
the report at R+0x200; r_ke_malloc (r_modules_funcs_p[288], 12 bytes) returns a fresh
entry at R+0x100 or NULL. List primitives r_modules_funcs_p[80] (count), [28]
(extract) and [76] (push back) are stubs answered per case.
Observation: R..R+0x300 compared (keys stored into the chosen entry).
Domain: lengths 0..31 (11 and below rejected), lists of 0..3 entries, limits 1..4."""
from struct import pack

from btdm_app_fixtures import case_memory

R = 0x427000
ENV, ENTRIES, NEW, REPORT = R, R + 0x40, R + 0x100, R + 0x200
EXTRA_COMPARE = ((R, 0x300),)


def key(r):
    return (r[2] << 24 | r[4] << 16 | r[5] << 8 | r[6], r[7] << 24 | r[8] << 16 | r[9] << 8 | r[10])


REP = bytes([0x1e, 0x2b, 0x31, 0x00, 0x42, 0x53, 0x64, 0x75, 0x86, 0x97, 0xa8]) + bytes(range(21))


def _case(base, length=20, addr=True, entries=(), limit=4, count=None, alloc=True, extract=1):
    args, mem = base[0]
    env = bytearray(0x40)
    env[12:14] = pack("<H", limit)
    env[16:20] = pack("<I", ENTRIES if entries else 0)
    env[20:24] = pack("<I", ENTRIES if entries else 0)
    ent = bytearray(0xc0)
    for k, (k1, k2) in enumerate(entries):
        nxt = ENTRIES + 0x10 * (k + 1) if k + 1 < len(entries) else 0
        ent[0x10 * k:0x10 * k + 12] = pack("<III", nxt, k1, k2)
    overlay = [(ENV, bytes(env)), (ENTRIES, bytes(ent)), (NEW, bytes(range(0x30, 0x40))),
               (REPORT, REP)]
    model = {"ip_slot_2340": ENV, "mod_slot_80": len(entries) if count is None else count,
             "mod_slot_288": NEW if alloc else 0, "mod_slot_28": extract}
    return (REPORT if addr else 0, length), case_memory(mem, overlay, model)


K = key(REP)
SCENARIOS = [
    dict(length=11), dict(addr=False),                # rejected inputs
    dict(),                                           # empty list: new entry
    dict(entries=[K]),                                # duplicate at the head
    dict(entries=[(1, 2), (K[0], 5), K]),             # duplicate deeper, partial key match before
    dict(entries=[(1, 2), (3, 4)]),                   # not found, room: new entry
    dict(entries=[(1, 2), (3, 4)], alloc=False),      # allocation fails
    dict(entries=[(1, 2), (3, 4)], limit=2),          # full: oldest recycled
    dict(entries=[(1, 2), (3, 4)], limit=2, extract=0),   # recycle extract fails (assert)
    dict(entries=[], limit=0, count=0),               # full with no oldest entry
    dict(entries=[(K[0], K[1] ^ 1)]),                 # first key equal, second differs
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
