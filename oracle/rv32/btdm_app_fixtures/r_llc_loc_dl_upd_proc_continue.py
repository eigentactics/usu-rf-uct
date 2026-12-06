# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llc_loc_dl_upd_proc_continue (llc_dl_upd.o, libbtdm_app.a, wave55).

Local data-length update procedure: (link_id, status). Model (R = 0x427000, inside
the wave55 big-BSS map, zero after the family fill):
  llc_env[link] (wave55 LAYOUT 0x411800 + 4 link) -> R: the link env ([28]/[29] TX/RX
          PHY, 3 = coded; +20/+22/+24/+26 current max TX/RX octets and times; +66 u16
          feature bits, 0x80 = vendor long-packet option; [49] bit 3; [69] flags)
  r_ip_funcs_p[1652] (procedure get) returns the procedure at R+0x100: +8/+10/+12/+14
          requested TX octets, TX time, RX octets, RX time; [16] pending flag
  r_ip_funcs_p[1664] procedure state (0 start, 1 response received, other: invalid)
  r_modules_funcs_p[392] coexistence long-packet check, its calls answered in order
  bt_rf_coex_cfg_p (arena word) -> R+0x200, whose +68 points at the coded-time limits
          at R+0x280 (+0 RX, +2 TX)
  r_plf_funcs_p[56] configuration at R+0x300 ([13] number of links)
Observation: R..R+0x300 compared (the body clamps the procedure's times and updates
the env); every callee's arguments are recorded by the family stubs (btdm_live_args).
One direction is outside the domain: +0x14a tests the re-read link env pointer for
NULL; the same slot was dereferenced on entry ([28]/[29]), so a NULL env faults there.
Domain: links 0..3, PHYs 1..3, times 0x148..0x4290 and octets 27..251, status 0 or an
error code."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
ENV, PROC, CFGP, LIMITS, CFG = R, R + 0x100, R + 0x200, R + 0x280, R + 0x300
LLC_ENV = ARENA + 71680
P_COEX_CFG = 5676

EXTRA_COMPARE = ((R, 0x300),)


def _case(base, link=1, status=0, state=0, tx_phy=1, rx_phy=1, coex=(0,), times=(0x0a00, 0x0a00),
          octets=(251, 251), cur=None, feat=0, env49=0, links=4, pending=0, limits=(0x0c00, 0x0b00),
          check=0, cfg_null=False):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[P_COEX_CFG:P_COEX_CFG + 4] = pack("<I", 0 if cfg_null else CFGP)
    env = bytearray(((j * 7 + 2) & 0xff) for j in range(0x100))
    env[28], env[29], env[49], env[69] = tx_phy, rx_phy, env49, 0xff
    env[66:68] = pack("<H", feat)
    env[20:28] = pack("<4H", *(cur or (octets[0], octets[1], times[0], times[1])))
    proc = bytearray(((j * 3 + 1) & 0xff) for j in range(0x40))
    proc[8:16] = pack("<4H", octets[0], times[0], octets[1], times[1])
    proc[16] = pending
    cfgp = bytearray(0x80)
    cfgp[68:72] = pack("<I", LIMITS)
    cfg = bytearray(16)
    cfg[13] = links
    overlay = [(LLC_ENV + 4 * link, pack("<I", ENV)), (ENV, bytes(env)), (PROC, bytes(proc)),
               (CFGP, bytes(cfgp)), (LIMITS, pack("<HH", *limits)), (CFG, bytes(cfg))]
    model = {"ip_slot_1652": PROC, "ip_slot_1664": state, "mod_slot_392": list(coex),
             "plf_slot_56": CFG, "ip_slot_812": check, "ip_slot_1676": 0, "ip_slot_1680": 0}
    return (link, status), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(state=0),                                    # start, 1M: times clamped to 0x848
    dict(state=0, times=(0x0400, 0x0300)),            # start, times below the clamp
    dict(state=0, feat=0x80, env49=8),                # long packets allowed: no clamp
    dict(state=0, feat=0x80, env49=0),                # option without the link bit: clamp
    dict(state=0, feat=0x80, env49=8, links=1),       # link beyond the configured count: clamp
    dict(state=0, tx_phy=3, coex=(0,)),               # coded TX: raised to 0x0a90, no coex limit
    dict(state=0, tx_phy=3, coex=(1, 1), times=(0x4000, 0x0a00)),   # coded TX, coex limit
    dict(state=0, tx_phy=3, coex=(1, 0), times=(0x4000, 0x0a00)),   # coded TX, second check off
    dict(state=0, tx_phy=3, rx_phy=3, coex=(1, 1, 1, 1), times=(0x0500, 0x4000)),  # both coded
    dict(state=0, tx_phy=3, rx_phy=3, coex=(0, 0)),   # both coded, no coex
    dict(state=0, rx_phy=3, coex=(1, 1), times=(0x0a00, 0x4000), limits=(0x0900, 0x0b00)),  # RX coded, low limit
    dict(state=0, tx_phy=3, coex=(1, 1), times=(0x4000, 0x0a00), limits=(0x0c00, 0x0800)),  # TX limit below floor
    dict(state=0, rx_phy=3, coex=(1, 0), times=(0x0a00, 0x4000)),   # RX coded, second check off
    dict(state=0, rx_phy=3, coex=(1, 1), times=(0x0a00, 0x0a00), limits=(0x0b00, 0x0b00)),  # RX within limit
    dict(state=1, status=0, tx_phy=3, rx_phy=3, times=(0x3000, 0x3100)),  # coded, already long
    dict(state=1, status=0),                          # response, nothing changed
    dict(state=1, status=0, cur=(27, 27, 0x148, 0x148)),            # changed, accepted: notify
    dict(state=1, status=0, cur=(27, 251, 0x0a00, 0x0a00), check=1),  # changed, refused
    dict(state=1, status=0, cur=(251, 27, 0x0a00, 0x0a00)),
    dict(state=1, status=0, cur=(251, 251, 0x148, 0x0a00)),
    dict(state=1, status=0, cur=(251, 251, 0x0a00, 0x148)),
    dict(state=1, status=0, tx_phy=3, rx_phy=3, times=(0x0500, 0x0600)),  # coded: raised times
    dict(state=1, status=0x1a, pending=1),            # remote rejected, pending flag cleared
    dict(state=2),                                    # invalid state: retail reports (assert)
    dict(state=2, pending=1),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
