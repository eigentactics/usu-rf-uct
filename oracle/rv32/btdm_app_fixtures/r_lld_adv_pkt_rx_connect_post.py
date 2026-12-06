# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_adv_pkt_rx_connect_post (lld_adv.o, lib_esp32c3_family, wave54).

(adv, packet, third, second, first, flag): builds the 60-byte LLD_ADV_END_IND-style
connection message from a received CONNECT_IND: the anchor (clock and phase from the
RX descriptor, corrected by the PHY's sync position and the optional coded-PHY
offset), the LLData fields of the packet, the three addresses and the CSA bit.
Model (R = 0x427000): the message r_ke_msg_alloc (r_modules_funcs_p[200], 60 bytes)
returns at R+0x100 (compared); the packet at R; addresses at R+0x60..; p_lld_env (arena
word) -> R+0x180 ([216] RX descriptor index); lld_adv_env (LAYOUT 0x411500) [adv] ->
the advertising env at R+0x200 (+116 properties, +120, [134]); exchange memory as EM
+ offset (model of f_lld_adv_rep_ind_handler_hack.py) with the RX descriptor at
EM+0x1000 + 20 d (+4 header, +6 rate in bits 14..15, +8/+10 clock, +12 fine count);
lld_exp_sync_pos_tab (a RAM table, LAYOUT 0x411600) zero as in the ROM image or set to
per-PHY positions (labelled: the values the controller writes are not pinned here);
sdk_cfg_priv_opts (arena) [60] bit 3 and +62 the coded-PHY correction.
Domain: rates 0..3, fine counts 0..1023, clocks near the 28-bit wrap, CSA on/off."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_lld_adv_rep_ind_handler_hack as A

ARENA = 0x400000
R = 0x427000
PKT, ADDRS, MSG, LLD, ADV = R, R + 0x60, R + 0x100, R + 0x180, R + 0x200
EM = A.EM
LLD_ADV_ENV, SYNC_POS = ARENA + 70912, ARENA + 71168
P_LLD_ENV, PRIV = 5800, 5824
EXTRA_COMPARE = ((MSG, 0x40),)
CALLBACK_EFFECTS = {"plf_slot_188": A._em_address}


def _case(base, rate=0, fine=100, clock=0x0123456, csa_prop=1, csa_bit=1, adv120=1, sync=(0, 0, 0, 0),
          coded_opt=0, coded_corr=0, flag=1, adv=1):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[P_LLD_ENV:P_LLD_ENV + 4] = pack("<I", LLD)
    arena[PRIV + 60] = 8 if coded_opt else 0
    arena[PRIV + 62:PRIV + 64] = pack("<H", coded_corr)
    pkt = bytearray(((j * 11 + 3) & 0xff) for j in range(0x40))
    lld = bytearray(0x100)
    lld[216] = 1
    advb = bytearray(0x100)
    advb[116:118] = pack("<H", 16 if csa_prop else 0)
    advb[120:122] = pack("<H", adv120)
    advb[134] = 0x5c
    desc = bytearray(0x40)
    d = 20
    desc[d + 4:d + 6] = pack("<H", csa_bit << 5)
    desc[d + 6:d + 8] = pack("<H", rate << 14)
    desc[d + 8:d + 14] = pack("<HHH", clock & 0xffff, (clock >> 16) & 0xffff, fine)
    overlay = [(PKT, bytes(pkt)), (ADDRS, bytes(range(0x70, 0x88))), (MSG, bytes(0x40)), (LLD, bytes(lld)),
               (LLD_ADV_ENV + 4 * adv, pack("<I", ADV)), (ADV, bytes(advb)), (EM + 0x1000, bytes(desc)),
               (SYNC_POS, pack("<4H", *sync))]
    model = {"mod_slot_200": MSG}
    return (adv, PKT, ADDRS, ADDRS + 6, ADDRS + 12, flag), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(), dict(rate=1), dict(rate=2), dict(rate=3),
    dict(fine=0), dict(fine=624), dict(fine=1000),            # phase wraps negative: clock steps back
    dict(clock=0), dict(clock=0x0fffffff),                    # 28-bit wrap
    dict(sync=(40, 24, 376, 120), rate=2),                    # per-PHY sync positions (labelled)
    dict(coded_opt=1, coded_corr=30, rate=2),                 # coded-PHY correction
    dict(coded_opt=1, coded_corr=30, rate=0),                 # correction only for coded rates
    dict(csa_prop=0), dict(csa_bit=0), dict(adv120=0), dict(flag=0),
    dict(fine=1023, sync=(600, 600, 600, 600)),               # phase out of range (assert, labelled)
    dict(clock=0x10000000),                                   # clock-high nibble set: retail asserts
                                                              # (defensive, as in the flash twin's log)
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
