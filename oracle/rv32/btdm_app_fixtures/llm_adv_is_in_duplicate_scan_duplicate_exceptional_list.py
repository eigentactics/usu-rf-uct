# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: llm_adv_is_in_duplicate_scan_duplicate_exceptional_list (wave56; arity-crossarchive-01 btdm lead).

(pkt, len): whether a received advertising packet is exempt from duplicate filtering.
pkt holds the advertiser address (+0..+5) and the advertising data (+6.., len bytes in all).
Retail: the duplicate-scan configuration comes from r_ip_funcs_p[2340] (the same block as
r_llm_update_duplicate_scan_exceptional_list's fixture: +40 enabled-type flags, +44 address
list, +52 mesh link-ID list; nodes {next, key}). No flags: 0. Flag 1: the address list is
walked with memcmp(node+4, pkt, 6) (+0x3c..+0x102). Flag 2 and AD type 0x29 at pkt[7]: the
link-ID list with memcmp(node+4, pkt+8, 4). pkt[len-2] & 0xef == 0 with flag 4 and type 0x2b:
1. Flags 8/16/32: the word at pkt+9 equals 03 03 27 18 / 28 18 / 59 18 (a 16-bit UUID list
of mesh provisioning, proxy, 0x1859): 1. Flag 64: the AD structures from pkt+6 are walked
within len - 7 for type 0x24 (+0xce..+0x12c).
The generic cases pass a buffer address as len, so pkt[len-2] read far outside the packet and
the walk bound never applied. Model (R = 0x427000): configuration at R, list nodes at
R+0x80 + 0x10 k, the packet at bufs[0]. Observation: the return value and R..R+0x200.
Domain: len 7..37 (an address and 1..31 bytes of advertising data), lists of 0..2 nodes."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
PKT = ARENA + 0x2800
R = 0x427000
NODES = R + 0x80
EXTRA_COMPARE = ((R, 0x200),)
ADDR = bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0x66])
OTHER = bytes([9, 9, 9, 9, 9, 9])


def _case(base, data, flags, addr_list=(), link_list=(), length=None, addr=ADDR):
    args, mem = base[0]
    env = bytearray(64)
    env[40:44] = pack("<I", flags)
    nodes = bytearray(0x80)
    k = 0
    for off, keys in ((44, addr_list), (52, link_list)):
        first = None
        for i, key in enumerate(keys):
            nxt = NODES + 0x10 * (k + 1) if i + 1 < len(keys) else 0
            nodes[0x10 * k:0x10 * k + 12] = pack("<I", nxt) + (key + bytes(8))[:8]
            first = first or NODES + 0x10 * k
            k += 1
        env[off:off + 4] = pack("<I", first or 0)
    pkt = addr + data
    arena = bytearray(mem)
    arena[PKT - ARENA:PKT - ARENA + 0x40] = (pkt + bytes(0x40))[:0x40]
    n = len(pkt) if length is None else length
    return (PKT, n), case_memory(arena, [(R, bytes(env)), (NODES, bytes(nodes))], {"ip_slot_2340": R})


FLAGS_AD = bytes([2, 0x01, 0x06])
MESH_MSG = bytes([6, 0x2a, 1, 2, 3, 4, 5])
PROV = bytes([6, 0x29, 0xaa, 0xbb, 0xcc, 0xdd, 0])
BEACON = bytes([3, 0x2b, 0, 0])
URI = bytes([3, 0x24, 1, 2])


def _uuid(u):
    return bytes([3, 0x03, u & 0xff, u >> 8])


SCENARIOS = [
    dict(data=FLAGS_AD, flags=0),
    dict(data=FLAGS_AD, flags=1, addr_list=(OTHER, ADDR)),
    dict(data=FLAGS_AD, flags=1, addr_list=(OTHER,)),
    dict(data=FLAGS_AD, flags=1),
    dict(data=PROV, flags=2, link_list=(bytes([0xaa, 0xbb, 0xcc, 0xdd]),)),
    dict(data=PROV, flags=2, link_list=(bytes([1, 2, 3, 4]), bytes([0xaa, 0xbb, 0xcc, 0xdd]))),
    dict(data=PROV, flags=2, link_list=(bytes([1, 2, 3, 4]),)),
    dict(data=PROV, flags=3),
    dict(data=MESH_MSG, flags=2),
    dict(data=BEACON, flags=4),
    dict(data=BEACON, flags=4, length=11),
    dict(data=bytes([3, 0x2b, 0, 0x10]), flags=4),
    dict(data=MESH_MSG, flags=4),
    # The UUID word is read at pkt+9, the fourth byte of the advertising data (after a flags AD);
    # the type-0x24 walk runs only when pkt[len-2] & 0xef is 0, hence the trailing zeros.
    dict(data=FLAGS_AD + _uuid(0x1827) + bytes([0]), flags=8),
    dict(data=FLAGS_AD + _uuid(0x1828) + bytes([0]), flags=16),
    dict(data=FLAGS_AD + _uuid(0x1859) + bytes([0]), flags=32),
    dict(data=FLAGS_AD + _uuid(0x1826) + bytes([0]), flags=8 | 16 | 32),
    dict(data=FLAGS_AD + _uuid(0x1828) + bytes([0]), flags=8 | 32 | 64),
    dict(data=FLAGS_AD + URI + bytes([0, 0]), flags=64),
    dict(data=FLAGS_AD + MESH_MSG + bytes([0, 0]), flags=64),
    dict(data=FLAGS_AD + URI + bytes([0, 0]), flags=64, length=10),
    dict(data=FLAGS_AD + bytes([0x10, 0]), flags=64),
    dict(data=bytes([0, 0]), flags=64),
    dict(data=FLAGS_AD + bytes([1]), flags=64),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
