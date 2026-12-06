# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_scan_process_pkt_rx_hack (lld_scan.o, libbtdm_app.a, wave56).

(index): drains the scanner's received packets. Each loop asks r_ip_funcs_p[676] for
a pending RX descriptor (answered per call, the last 0 ends the loop), reads the
descriptor in exchange memory and dispatches legacy (PDU <= 6) or extended packets to
the receive handlers, or reports CRC/length errors; at the end it clears the control
structure's bit 15.
Model (R = 0x427000): lld_scan_env (wave56 LAYOUT 0x411f00) -> env at R ([13] control
index, [23] active-scan flag, +4 x index -> scan activity at R+0x80: [54] u16 window,
[56] channel, [67] flag); p_lld_env (arena word) -> R+0x100 ([216] current RX
descriptor index); r_plf_funcs_p[240] configuration at R+0x180 ([24] extended scan
enabled); exchange memory modelled as EM + offset (r_plf_funcs_p[188], as in
f_lld_adv_rep_ind_handler_hack.py): RX descriptors at EM+0x1000 + 20 d (+2 status,
+4 header: PDU type in bits 0..3, length in bits 8..15, +16 extended-header length)
and the control structure at EM+0x1400 + 14 (9 x control index). The radio status
word 0x60031048 (bit 3: error) is the case's first read of that register.
Observation: R..R+0x200 and the touched exchange memory compared; the 12-byte RX
scratch handed to the handlers [1056]/[1036]/[1060] (a3, on the stack) snapshotted.
Three directions are left open (+0x1ac, +0x1d8, +0x1e6).
Domain: PDU types 0..15, statuses with and without the 0x602d error bits, windows
around the 1650 us limit, 1..3 pending descriptors."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_lld_adv_rep_ind_handler_hack as A

ARENA = 0x400000
R = 0x427000
ENV, SCAN, LLD, CFG = R, R + 0x80, R + 0x100, R + 0x180
EM = A.EM
LLD_SCAN_ENV = ARENA + 73472
P_LLD_ENV = 5668
RADIO = 0x60031048

EXTRA_COMPARE = ((R, 0x200), (EM + 0x1000, 0x40), (EM + 0x1400, 0x80))
CALLBACK_MEMORY = {"ip_slot_1056": ((3, 12),), "ip_slot_1036": ((3, 12),), "ip_slot_1060": ((3, 12),)}
CALLBACK_EFFECTS = {"plf_slot_188": A._em_address}


def _case(base, pending=(1, 0), pdu=0, status=0, window=1250, active=0, ext_cfg=1, length=0x10,
          ext=0x08, ctl_bit=True, radio=0, ctl=1):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[P_LLD_ENV:P_LLD_ENV + 4] = pack("<I", LLD)
    env = bytearray(0x40)
    env[0:4] = pack("<I", SCAN)                 # index 0
    env[13], env[23] = ctl, active
    scan = bytearray(0x80)
    scan[54:56] = pack("<H", window)
    scan[56] = 37
    lld = bytearray(0x100)
    lld[216] = 1
    cfg = bytearray(32)
    cfg[24] = ext_cfg
    desc = bytearray(0x40)
    d = 20 * 1
    desc[d + 2:d + 4] = pack("<H", status)
    desc[d + 4:d + 6] = pack("<H", pdu | (length << 8))
    desc[d + 16:d + 18] = pack("<H", ext)
    ctlb = bytearray(0x80)
    off = 14 * ((9 * ctl) & 0xff)
    ctlb[off:off + 2] = pack("<H", 0x8123 if ctl_bit else 0x0123)
    overlay = [(LLD_SCAN_ENV, pack("<I", ENV)), (ENV, bytes(env)), (SCAN, bytes(scan)),
               (LLD, bytes(lld)), (CFG, bytes(cfg)), (EM + 0x1000, bytes(desc)),
               (EM + 0x1400, bytes(ctlb)), (RADIO, pack("<I", radio))]
    model = {"ip_slot_676": list(pending), "plf_slot_240": CFG}
    return (0,), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(pending=(0,)),                               # nothing pending, control bit cleared
    dict(pending=(0,), ctl_bit=False),                # nothing pending, bit already clear
    dict(pdu=0),                                      # ADV_IND
    dict(pdu=0, active=1),                            # active scan: request scheduled
    dict(pdu=3),                                      # SCAN_REQ type: blocked by mask
    dict(pdu=6),                                      # ADV_SCAN_IND
    dict(pdu=7, length=0x10, ext=0x08),               # extended, header within length
    dict(pdu=7, length=0x04, ext=0x08),               # extended, header too long
    dict(pdu=7, ext_cfg=0),                           # extended scan off
    dict(pdu=9),                                      # reserved type
    dict(pdu=0, status=0x0001),                       # CRC error
    dict(pdu=0, status=0x0001, radio=8),              # error with radio status bit 3
    dict(pdu=0, status=0x0001, radio=8, active=1),
    dict(pdu=0, window=1651),                         # window above the limit
    dict(pdu=2, pending=(1, 1, 0)),                   # two packets
    dict(pdu=7, length=0x20, ext=0x01, pending=(1, 0)),
    dict(pdu=8),                                      # PDU 8 (mask bit): blocked
    dict(pdu=0, ctl=2),                               # another control index
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
