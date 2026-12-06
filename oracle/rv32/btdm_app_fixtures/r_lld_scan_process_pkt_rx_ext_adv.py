# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_scan_process_pkt_rx_ext_adv (lld_scan.o, libbtdm_app.a, wave56).

(index, pdu_type, descriptor, out): decodes an extended advertising PDU's common
header from the RX descriptor into the caller's out block ([0] extended-header length,
[4], [5] data length, +6 header flags) and dispatches to the scanner state's handler
r_ip_funcs_p[1040 + 4 state]; PDU types 0..6 return at once, and the patch hook
r_ip_funcs_p[2040] may take over. Model (R = 0x427000): lld_scan_env (LAYOUT 0x411f00)
-> env at R, its [index] -> scan activity at R+0x40 ([61] state, [62]); the out block at
R+0x100 (compared); exchange memory as EM + offset with the RX descriptor at
EM+0x1000 + 20 d (+4 header: length in bits 8..15, +16 extended header: length bits
0..5 and flags).
Domain: PDU types 0..15, extended-header lengths 0..63 within and beyond the PDU
length (labelled: retail reports), states 0..3 and 4 (labelled)."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_lld_adv_rep_ind_handler_hack as A

ARENA = 0x400000
R = 0x427000
ENV, SCAN, OUT = R, R + 0x40, R + 0x100
EM = A.EM
LLD_SCAN_ENV = ARENA + 73472
EXTRA_COMPARE = ((R, 0x140),)
CALLBACK_EFFECTS = {"plf_slot_188": A._em_address}


def _case(base, pdu=7, ext=0x0a, ext_flags=0x40, length=0x20, state=1, hook=0, d=1):
    args, mem = base[0]
    env = bytearray(0x40)
    env[0:4] = pack("<I", SCAN)
    scan = bytearray(((j * 3 + 1) & 0xff) for j in range(0x80))
    scan[61], scan[62] = state, 7
    desc = bytearray(0x40)
    desc[20 * d + 4:20 * d + 6] = pack("<H", (length << 8) | 7)
    desc[20 * d + 16:20 * d + 18] = pack("<H", (ext_flags << 8) | ext)
    overlay = [(LLD_SCAN_ENV, pack("<I", ENV)), (ENV, bytes(env)), (SCAN, bytes(scan)),
               (OUT, bytes([0xee]) * 0x40), (EM + 0x1000, bytes(desc))]
    return (0, pdu, d, OUT), case_memory(mem, overlay, {"ip_slot_2040": hook})


SCENARIOS = [
    dict(pdu=6),                                      # legacy PDU: nothing to do
    dict(hook=1),                                     # patch hook takes over
    dict(state=0), dict(state=1), dict(state=2), dict(state=3),
    dict(state=4),                                    # unknown state (labelled: retail reports)
    dict(ext=0),                                      # no extended header
    dict(ext=0x20, length=0x10),                      # header longer than the PDU (labelled)
    dict(ext=0x3f, length=0xff, ext_flags=0xff),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
