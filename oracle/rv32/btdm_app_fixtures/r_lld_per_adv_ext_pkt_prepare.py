# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_per_adv_ext_pkt_prepare (lld_per_adv.o, libbtdm_app.a, wave55).

(activity, index, pdu_type, mode, tx_power, -, &header_cursor, &data_cursor; stack
word 0 = &remaining): builds one periodic-advertising TX descriptor at
EM+0x1400+14 index and its extended header, and returns the packet duration.
env = lld_per_adv_env[activity]: [82] first descriptor / 9, [86] TX power, +47 the
5-byte ACAD source, +58 interval, +74 aux slot count, [85] rate, [87] channel,
[89..91] written on the first descriptor. The first descriptor (index == 9 [82]) also
gets the 9-byte ACAD; a payload that does not fit 254 - header bytes is chained
(+0xa2..+0xd6) and costs (duration + 300) / 30 + 1 aux slots (+0x214..+0x226).
r_ip_funcs_p[318] is the TX power adjustment (tenths of dB), r_modules_funcs_p[1] the
duration, r_modules_funcs_p[104] the coexistence configuration (or NULL). With one,
descriptor word +10 gets cfg[5] in bits 8..11 (`and 0xfffff0ff`, +0x454..+0x45c) and
then cfg[4] at bit 12: `lui s5,0xfffff` (+0x44a), `addi s5,s5,-1` (+0x496),
`and s1,s1,s5` (+0x49a): only bit 12 is cleared, bits 13..15 are kept.
Model (R = 0x427000): env at R; p_lld_env (arena word) -> R+0x100 (+212 the interval
that selects the short-interval bit); the configuration at R+0x180 (or NULL); the
three cursors at R+0x1c0; exchange memory as EM + offset (r_plf_funcs_p[188],
f_lld_adv_rep_ind_handler_hack.py); the callees' returns per case.
Observation: return value, env, cursors, the descriptor block and the header area
(EM+0x800) compared.
Domain: activities 0..3, indices 0..17, modes 0..3, pdu types 0..15, channels 0..63,
rates 0..7, cfg[5] 0..15, remaining lengths 0..1650. Labelled beyond-domain cases reach
retail's assertions and continue: mode 4 (line 500), channel 64 (688), rate 8 (796),
an aux slot count above 0x1fff (797), pdu type 16 (294) and cfg[5] above 15 (831).
Only cfg[5] >= 0x20 sets descriptor bits 13..15 (the aux count's high byte fills bits
0..7 at most), so Bug #67 (the C cleared bits 12..15, `& 0x0fff`) is reached only past
line 831."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_lld_adv_rep_ind_handler_hack as A

ARENA = 0x400000
R = 0x427000
LLDB, CFGB, CUR = R + 0x100, R + 0x180, R + 0x1c0
EM = A.EM
PER_ADV_ENV = ARENA + 72192
P_LLD_ENV = 5696
LOG = ARENA + 68352
EXTRA_COMPARE = ((R, 0x100), (CUR, 8), (EM + 0x1400, 0x100), (EM + 0x800, 0x40))
CALLBACK_EFFECTS = {"plf_slot_188": A._em_address}


def _case(base, act=1, index=0, first=0, pdu=3, mode=1, power=0, remaining=100,
          header=0x0800, data=0x0c00, env_power=0x14, rate=1, channel=5, aux=0x0102,
          adjust=-35, duration=500, cfg=(1, 5), lld_interval=40, log=0):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[P_LLD_ENV:P_LLD_ENV + 4] = pack("<I", LLDB)
    env = bytearray((0x40 + 3 * j) & 0xff for j in range(0x100))
    env[82] = first
    env[86], env[85], env[87] = env_power, rate, channel
    env[58:60] = pack("<H", 0x0a50)
    env[74:76] = pack("<H", aux)
    lld = bytearray(0x100)
    lld[212:214] = pack("<H", lld_interval)
    slots = bytearray(0x10)
    slots[4 * act:4 * act + 4] = pack("<I", R)
    descs = bytes((0x17 * j + 3) & 0xff for j in range(0x100))
    overlay = [(R, bytes(env)), (PER_ADV_ENV, bytes(slots)), (LLDB, bytes(lld)),
               (CUR, pack("<HHH", header, data, remaining)), (EM + 0x1400, descs),
               (EM + 0x800, bytes(0x40)), (LOG, pack("<i", log))]
    if cfg:
        overlay.append((CFGB, bytes([0x11, 0x22, 0x33, 0x44, cfg[0], cfg[1], 0x66, 0x77])))
    model = {"ip_slot_1272": adjust & 0xffffffff, "mod_slot_4": duration,
             "mod_slot_416": CFGB if cfg else 0}
    full = (act, index, pdu, mode, power, 0, CUR, CUR + 2, CUR + 4)
    return full, case_memory(arena, overlay, model)


SCENARIOS = [
    dict(),                                           # plain, no TX power
    dict(power=1),                                    # TX power byte (adjust -35: -3)
    dict(power=1, adjust=47),
    dict(first=1, index=9),                           # first descriptor: ACAD
    dict(first=1, index=9, power=1),
    dict(remaining=300),                              # chained (aux pointer)
    # Non-first, no TX-power field, chained: budget_header starts at zero and
    # retail inserts the one-byte extended-header flags field (+0xba).
    dict(first=1, index=0, remaining=300),
    dict(remaining=300, power=1),
    dict(remaining=300, first=1, index=9, power=1),
    dict(remaining=250, first=1, index=9),            # 250 + 10 header > 254
    dict(remaining=0),                                # nothing left
    dict(remaining=1650, duration=2120),
    dict(cfg=None),                                   # no coexistence configuration
    dict(cfg=(0, 15)),
    dict(log=3),                                      # ets_printf
    dict(lld_interval=51),                            # short-interval bit clear
    dict(mode=3, pdu=15, channel=63, rate=7, act=3, index=17),
    dict(act=0, mode=0, pdu=0, channel=0, rate=0),
    dict(mode=4),                                     # labelled: line 500
    dict(channel=64),                                 # labelled: line 688
    dict(rate=8),                                     # labelled: line 796
    dict(aux=0x2000),                                 # labelled: line 797
    dict(remaining=300, duration=250000),             # labelled: aux count 0x20b0 (797)
    dict(pdu=16),                                     # labelled: line 294
    dict(cfg=(1, 0x2e)),                              # labelled: line 831
    dict(cfg=(0, 0xff), power=1),                     # labelled: line 831
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
