# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_hci_send_2_host (hci.o, libbtdm_app.a, wave55).

(message): routes a kernel message (header at message - 12: -8 u16 id, -6 u16
destination, -4 u16 parameter/opcode; message[0] event code) to the host task.
Model (R = 0x427000): the message at R+0x40 (header from R+0x34); the HCI descriptor
lookups r_ip_funcs_p[36]/[38]/[39] return descriptors at R+0x100 (byte 1, or byte 2
bits 4..5, select the route) or NULL; r_plf_funcs_p[14] returns the configuration at
R+0x180 ([13] = 4 links); hci_ext_host (big-BSS LAYOUT 0x411200) selects the external
host path; r_hli_funcs_p (arena word) points at the coexistence stub table so its
entry 5 (link index -> connection handle) is the stub coex_slot_20, answered per case.
Observation: R..R+0x200 compared (the destination rewrite), the release and send
calls recorded by the family stubs.
Domain: ids 0x1101..0x1106 and others, keys 0 and non-zero, links 0..5 (4 and 5
beyond the configured count), mapped handles 0..3 and 255."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
MSG, DESC, CFG = R + 0x40, R + 0x100, R + 0x180
HCI_EXT_HOST = ARENA + 70144
P_HLI = 5708
COEX_TBL = 0x424000
EXTRA_COMPARE = ((R, 0x200),)


def _case(base, mid=0x1104, dest=1, key=0x0c05, evt=0x3e, desc=(0x3e, 1, 0x10), ext=0,
          internal=0, link_map=2, no_desc=False):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[P_HLI:P_HLI + 4] = pack("<I", COEX_TBL)
    hdr = pack("<IHHH", 0, mid, dest, key) + bytes([0, 0])
    msg = hdr + bytes([evt]) + bytes(range(1, 16))
    cfg = bytearray(16)
    cfg[13] = 4
    overlay = [(R, bytes(0x200)), (MSG - 12, msg), (DESC, bytes(desc) + bytes(5)), (CFG, bytes(cfg)),
               (HCI_EXT_HOST, bytes([ext]))]
    d = 0 if no_desc else DESC
    model = {"ip_slot_124": internal, "ip_slot_144": d, "ip_slot_152": d, "ip_slot_156": d,
             "plf_slot_56": CFG, "coex_slot_20": link_map, "mod_slot_216": 0, "mod_slot_224": 0,
             "ip_slot_92": 0}
    return (MSG,), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(internal=1),                                 # consumed internally: released
    dict(ext=1),                                      # external host
    dict(mid=0x1101, key=0),                          # command complete without opcode: route 0
    dict(mid=0x1102, key=0x2005, desc=(0, 0, 0x10)),  # opcode route 1 (link event)
    dict(mid=0x1101, key=0x2005, desc=(0, 0, 0x20)),  # opcode route 2
    dict(mid=0x1101, key=0x2005, desc=(0, 0, 0x30)),  # route 3: reported
    dict(mid=0x1101, key=0x2005, no_desc=True),       # unknown opcode
    dict(mid=0x1103, key=0x0013, desc=(0, 0x01, 0)),  # event by code: route 1
    dict(mid=0x1103, key=0x0013, desc=(0, 0x00, 0)),  # route 0
    dict(mid=0x1103, no_desc=True),
    dict(mid=0x1104, desc=(0, 0x02, 0)),              # LE event: route 2
    dict(mid=0x1104, desc=(0, 0x02, 0), dest=4),      # route 2, link beyond count
    dict(mid=0x1104, no_desc=True),
    dict(mid=0x1106, dest=0),                         # ACL data: route 2
    dict(mid=0x1106, dest=5),                         # ACL data beyond count
    dict(mid=0x1105),                                 # unknown id
    dict(mid=0x1104, desc=(0, 0x01, 0), dest=4),      # route 1, link beyond count
    dict(mid=0x1104, desc=(0, 0x01, 0), dest=1, link_map=255),   # no connection handle
    dict(mid=0x1104, desc=(0, 0x01, 0), dest=3, link_map=3),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
