# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llm_update_duplicate_scan_exceptional_list (llm.o, libbtdm_app.a, wave56).

(operation, selector, data): adds to (0), removes from (1) or clears (2) the duplicate-
scan exception lists: selector 0 device addresses (6-byte keys), 1 mesh link IDs
(4-byte keys), 2..6 flag-only types. Model (R = 0x427000): the duplicate-scan
configuration r_ip_funcs_p[2340] at R (+40 enabled-type flags, +44 address list head,
+52 link-ID list head); list nodes (12 bytes: next, key) at R+0x80 + 0x10 k; the key
at R+0x180; the node r_ke_malloc returns at R+0x100 or NULL; the list primitives
(extract [28], free [272], push back [76], flush) are recorded stubs.
Observation: R..R+0x200 compared.
Domain: operations 0..3, selectors 0..7, data NULL or a key, lists of 0..2 nodes with
and without a matching key."""
from struct import pack

from btdm_app_fixtures import case_memory

R = 0x427000
NODES, NEW, KEY = R + 0x80, R + 0x100, R + 0x180
EXTRA_COMPARE = ((R, 0x200),)
K6 = bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0x66])


def _case(base, op, sel, data=True, flags=0x05, addr_list=(), link_list=(), alloc=True):
    args, mem = base[0]
    env = bytearray(64)
    env[40:44] = pack("<I", flags)
    nodes = bytearray(0x80)
    k = 0
    for off, keys in ((44, addr_list), (52, link_list)):
        first = None
        for i, key in enumerate(keys):
            addr = NODES + 0x10 * k
            nxt = NODES + 0x10 * (k + 1) if i + 1 < len(keys) else 0
            nodes[0x10 * k:0x10 * k + 12] = pack("<I", nxt) + (key + bytes(8))[:8]
            first = first or addr
            k += 1
        env[off:off + 4] = pack("<I", first or 0)
    overlay = [(R, bytes(env)), (NODES, bytes(nodes)), (NEW, bytes(range(0x40, 0x50))), (KEY, K6 + bytes(10))]
    model = {"ip_slot_2340": R, "mod_slot_288": NEW if alloc else 0}
    return (op, sel, KEY if data else 0), case_memory(mem, overlay, model)


OTHER = bytes([9, 9, 9, 9, 9, 9])
SCENARIOS = [
    dict(op=3, sel=0),                                # bad operation -> 12
    dict(op=0, sel=0, data=False),                    # no key -> 18
    dict(op=2, sel=3, data=False),                    # clear both lists
    dict(op=2, sel=4, data=False),                    # clear a flag type only
    dict(op=0, sel=7),                                # bad selector -> 18
    dict(op=0, sel=4), dict(op=1, sel=4),             # flag-only types
    dict(op=0, sel=0),                                # add to an empty address list
    dict(op=0, sel=0, alloc=False),                   # allocation fails -> 7
    dict(op=0, sel=0, addr_list=(OTHER, K6)),         # already listed: nothing to do
    dict(op=0, sel=0, addr_list=(OTHER,)),            # add after another key
    dict(op=1, sel=0, addr_list=(OTHER, K6)),         # remove, the list keeps a node
    dict(op=1, sel=0, addr_list=(K6,)),               # remove the last address
    dict(op=1, sel=0, addr_list=(OTHER,)),            # remove a key not listed
    dict(op=0, sel=1, link_list=(K6[:4],)),           # link ID already listed
    dict(op=1, sel=1, link_list=(K6[:4],), flags=0x07),   # remove the last link ID
    dict(op=0, sel=1),                                # add a link ID
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
