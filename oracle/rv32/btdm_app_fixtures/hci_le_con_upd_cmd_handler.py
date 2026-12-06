# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: hci_le_con_upd_cmd_handler (llc_con_upd.o, lib_esp32c3_family, wave54).

HCI LE Connection Update: (link, cmd, opcode). cmd: +2/+4 interval min/max, +6 latency,
+8 timeout, +10/+12 CE length min/max. Model (R = 0x427000): llc_env[link] (LAYOUT
0x411400) -> link env at R ([28]/[29] TX/RX PHY, [48] feature bits, +66 role bit 0,
[68] procedure flags, [69] bit 4 update in progress) or NULL; the link-count
configuration r_plf_funcs_p[56] at R+0x100 ([13] = 4); the connection-update message
from r_ke_msg_alloc (48 bytes) at R+0x140; the long-range query r_ip_funcs_p[1992]
and parameter check [1512] answered per case.
Observation: R..R+0x180 compared; callee arguments recorded by the family stubs.
Domain: links 0..3 and 4 (beyond the count), intervals 6..3200 and below 10 (the
long-range check), PHYs 1..3, roles, feature bits."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
ENV, CFG, MSG = R, R + 0x100, R + 0x140
LLC_ENV = ARENA + 70656
CMD = 0x2800
EXTRA_COMPARE = ((R, 0x180),)


def _case(base, link=1, env=True, imin=0x18, imax=0x28, lat=0, to=0x1f4, cmin=0, cmax=0,
          tx=1, rx=1, feat=2, role=0, proc=0, busy=0, lr=0, check=1):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[CMD:CMD + 14] = pack("<7H", 0, imin, imax, lat, to, cmin, cmax)
    e = bytearray(((j * 7 + 1) & 0xff) for j in range(0x80))
    e[28], e[29], e[48] = tx, rx, feat
    e[66:68] = pack("<H", role)
    e[68], e[69] = proc, busy
    cfg = bytearray(32)
    cfg[13] = 4
    overlay = [(LLC_ENV + 4 * link, pack("<I", ENV if env else 0)), (ENV, bytes(e)), (CFG, bytes(cfg)),
               (MSG, bytes(0x40))]
    model = {"plf_slot_56": CFG, "ip_slot_1992": lr, "ip_slot_1512": check, "mod_slot_200": MSG}
    return (link, CMD + ARENA, 0x2013), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(),                                           # accepted
    dict(imin=8, lr=2),                               # short interval on a long-range link -> 18
    dict(imin=8, lr=0, tx=3),                         # short interval, coded TX -> 18
    dict(imin=8, lr=0, rx=3),                         # short interval, coded RX -> 18
    dict(imin=8, lr=1),                               # short interval, allowed
    dict(link=4),                                     # beyond the link count -> 12
    dict(env=False),                                  # no connection -> 12
    dict(proc=3),                                     # procedures busy -> 12
    dict(feat=0, role=0),                             # peer lacks the procedure, master -> 26
    dict(feat=0, role=1),                             # ... slave: allowed
    dict(busy=16),                                    # update already in progress -> 58
    dict(check=0),                                    # parameters rejected -> 18
    dict(cmin=0x60, cmax=0x70),                       # CE lengths above the doubled intervals
    dict(imin=6, imax=3200, lat=499, to=3200),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
