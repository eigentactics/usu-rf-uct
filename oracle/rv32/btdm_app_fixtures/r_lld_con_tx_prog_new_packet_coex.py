# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_con_tx_prog_new_packet_coex (lld_con.o, libbtdm_app.a, wave56).

(env): programs a connection TX descriptor's coexistence fields. env is the link's
lld_con env: [142] link, [145] ring slot, [146] packets already programmed.
- Nothing programmed yet ([146] == 0): reads the CS word EM+0x400+90 link (bits 0..4
  the link type), asks r_modules_funcs_p[480](type, link, &a, &b) for the two PTI
  priority bits and rewrites the CS word as type | a<<7 | b<<6 | rwip_coex_cfg[1]
  bits 2, 1, 0 at 8, 9, 10 (+0x34..+0xfa).
- Then r_modules_funcs_p[416](type != 2) returns the coexistence configuration or NULL
  (+0xfe..+0x132). With one, the descriptor word EM+0x1400+14 (slot + 9 link)+10 gets
  cfg[5] in bits 8..11 (`and 0xfffff0ff`, +0x1a4..+0x1b6; line 831 asserts cfg[5]
  above 15 and continues) and then cfg[4] at bit 12: `lui s5,0xfffff` (+0x19a),
  `addi s5,s5,-1` (+0x1a8), `and s2,s2,s5` (+0x1f8), so only bit 12 is cleared and
  bits 13..15 of the descriptor word are kept.
Model (R = 0x427000): env at R; the configuration at R+0x100 (or NULL);
rwip_coex_cfg with the pinned ROM bytes (r_lld_con_start.py); exchange memory as EM +
offset (r_plf_funcs_p[188], f_lld_adv_rep_ind_handler_hack.py) with patterned CS and
descriptor blocks; r_modules_funcs_p[480]'s out-parameters as in r_lld_con_start.py.
Observation: the return value, the CS block and the descriptor block compared.
Domain: links 0..3, slots 0/1, priority bits 0/1, cfg[4] 0/1, cfg[5] 0..15,
descriptor words with any bits 13..15; cfg[5] above 15 is labelled (retail asserts at
line 831 and continues), as is a priority bit of 2 (lines 66/67).
Bug #68: the C cleared bits 12..15 (`& 0x0fff`) before or-ing cfg[4] << 12."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import r_lld_con_start as C

R = 0x427000
CFGB = R + 0x100
EM = C.EM
EXTRA_COMPARE = ((R, 0x100), (EM + 0x400, 0x180), (EM + 0x1400, 0x200))
CALLBACK_EFFECTS = C.CALLBACK_EFFECTS


def _case(base, link=1, slot=0, done=0, cfg=(1, 5), pti=(0, 1), log=0, cs_type=0x0b,
          desc=0xe5a5):
    args, mem = base[0]
    env = bytearray((0x30 + j) & 0xff for j in range(0x100))
    env[142], env[145], env[146] = link, slot, done
    cs = bytearray((0x21 * j + 7) & 0xff for j in range(0x180))
    cs[90 * link:90 * link + 2] = pack("<H", 0xab00 | cs_type)
    descs = bytearray((0x13 * j + 1) & 0xff for j in range(0x200))
    index = (slot + 9 * link) & 0xff
    descs[14 * index + 10:14 * index + 12] = pack("<H", desc)
    overlay = [(R, bytes(env)), (EM + 0x400, bytes(cs)), (EM + 0x1400, bytes(descs)),
               (C.COEX_CFG, bytes.fromhex(C.ROM[C.COEX_CFG])), (C.LOG, pack("<i", log))]
    if cfg:
        overlay.append((CFGB, bytes([0x11, 0x22, 0x33, 0x44, cfg[0], cfg[1], 0x66, 0x77])))
    model = {"mod_slot_416": CFGB if cfg else 0, "w56_pti": pti}
    return (R,), case_memory(mem, overlay, model)


SCENARIOS = [
    dict(),                                           # descriptor bits 13..15 set, kept
    dict(done=1),                                     # CS already programmed
    dict(link=0, slot=1, cfg=(0, 0), desc=0xffff),
    dict(link=3, slot=1, cfg=(1, 15), desc=0x2000),
    dict(link=2, cfg=(0, 9), desc=0x4123, pti=(1, 0)),
    dict(link=1, slot=1, done=1, cfg=(1, 0), desc=0x8000),
    dict(cs_type=0x02),                               # link type 2: configuration of type 0
    dict(cs_type=0x02, done=1, desc=0x6fff),
    dict(cfg=None),                                   # no configuration: returns 0
    dict(cfg=None, done=1),
    dict(log=3),                                      # log level 3: ets_printf
    dict(pti=(1, 1), desc=0xa000),
    dict(cfg=(1, 0x2e), desc=0x0000),                 # cfg[5] above 15 (labelled: line 831)
    dict(pti=(2, 0)),                                 # priority bit 2 (labelled: line 66)
    dict(pti=(0, 2)),                                 # (labelled: line 67)
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
