# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_adv_adv_data_set (lld_adv.o, lib_esp32c3_family, wave54).

(adv, length, data, release_old, release_kind): env = lld_adv_env[adv] (+0x16).
- Legacy activity (env +116 bit 4, +0x24..+0x46): descriptor d = 14 (9 adv & 0xff).
  With release_old the old data pointer EM+0x1400+d+4 is read (+0x5a..+0x74); the
  length byte EM+0x1400+d+3 becomes length + 6 (+0x78..+0xc0) and the data pointer is
  stored (+0xcc). r_modules_funcs_p[104] (mode 3 if env +116 bit 2, else 2; +0xd0..+0xe8)
  returns the coexistence configuration or NULL. With one (and log level > 2,
  ets_printf(.LC2, cfg[4], cfg[5]) at +0xfc..+0x110), descriptor word +10 gets cfg[5]
  in bits 8..11 (`lui a5,0xf` check at +0x118..+0x120, line 831 asserts and continues;
  `addi a5,s8,255` = 0xfffff0ff at +0x152) and then cfg[4] at bit 12: `lui s8,0xfffff`
  (+0x148), `addi s8,s8,-1` (+0x194), `and s1,s1,s8` (+0x198): only bit 12 is cleared,
  bits 13..15 of the descriptor word are kept. No assertion guards cfg[4].
- Extended activity: r_osi_funcs_p[34] (+0x21e..+0x22a) supplies the 12-bit DID,
  env +118 keeps its SID (`lui a4,0xfffff`, +0x230..+0x23e); +130 length, +126 data, and
  r_ip_funcs_p[107](env[135]) updates the data. release_old reads descriptor 9 adv + 1.
- Then a non-zero old pointer is released by r_ip_funcs_p[55] (release_kind) or [54].
Model (R = 0x427000): env at R (lld_adv_env, LAYOUT 0x411500); the configuration at
R+0x100 (or NULL); exchange memory as EM + offset (r_plf_funcs_p[188],
f_lld_adv_rep_ind_handler_hack.py) with a patterned descriptor block; the log level
(LAYOUT 0x411100).
Observation: the return value, env and the descriptor block compared.
Domain: adv 0..3, lengths 0..249, both modes, cfg[4] 0/1, cfg[5] 0..15, descriptor words
with any bits 13..15 (exchange memory keeps what an earlier programming left there);
cfg[5] above 15 is labelled (retail asserts at line 831 and continues).
Bug #72: the C cleared bits 12..15 (`& 0x0fff`) before or-ing cfg[4] << 12."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_lld_adv_rep_ind_handler_hack as A

ARENA = 0x400000
R = 0x427000
CFGB = R + 0x100
EM = A.EM
LLD_ADV_ENV = ARENA + 70912
LOG = ARENA + 69888
EXTRA_COMPARE = ((R, 0x100), (EM + 0x1400, 0x200))
CALLBACK_EFFECTS = {"plf_slot_188": A._em_address}


def _case(base, adv=1, length=20, data=0x0a40, release_old=0, release_kind=0, legacy=1,
          mode3=0, cfg=(1, 5), desc=0xe5a5, old=0x0c80, log=0, token=0x5a5a3c3c,
          update=0x77, released=0x99, env118=0xb123, first_desc=0):
    # first_desc: 9 adv for advertising data, 9 adv + 1 for the scan response
    # (r_lld_adv_scan_rsp_data_set.py reuses this fixture).
    args, mem = base[0]
    arena = bytearray(mem)
    env = bytearray((0x30 + j) & 0xff for j in range(0x100))
    env[116:118] = pack("<H", (0x10 if legacy else 0) | (4 if mode3 else 0) | 0x0101)
    env[118:120] = pack("<H", env118)
    env[135] = 0x5c
    slots = bytearray(0x10)
    slots[4 * adv:4 * adv + 4] = pack("<I", R)
    descs = bytearray((0x13 * j + 1) & 0xff for j in range(0x200))
    index = (9 * adv + first_desc) & 0xff
    descs[14 * index + 10:14 * index + 12] = pack("<H", desc)
    descs[14 * index + 4:14 * index + 6] = pack("<H", old)
    nxt = (9 * adv + first_desc + 1) & 0xff
    descs[14 * nxt + 4:14 * nxt + 6] = pack("<H", old)
    overlay = [(R, bytes(env)), (LLD_ADV_ENV, bytes(slots)), (EM + 0x1400, bytes(descs)),
               (LOG, pack("<i", log))]
    if cfg:
        overlay.append((CFGB, bytes([0x11, 0x22, 0x33, 0x44, cfg[0], cfg[1], 0x66, 0x77])))
    model = {"mod_slot_416": CFGB if cfg else 0, "osi_slot_136": token, "ip_slot_428": update,
             "ip_slot_216": released, "ip_slot_220": released + 1}
    return (adv, length, data, release_old, release_kind), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(),                                           # descriptor bits 13..15 set, kept
    dict(desc=0xffff, cfg=(0, 0)),
    dict(desc=0x2000, cfg=(1, 15), adv=3),
    dict(desc=0x4123, cfg=(0, 9), adv=0),
    dict(desc=0x8000, cfg=(1, 0), mode3=1),
    dict(desc=0x0000, cfg=(1, 3)),
    dict(desc=0x6fff, mode3=1, length=249),
    dict(cfg=None),                                   # no configuration
    dict(log=3),                                      # ets_printf(.LC2, cfg[4], cfg[5])
    dict(log=3, cfg=(0, 12), desc=0xa000),
    dict(release_old=1),                              # old data released by r_ip_funcs_p[54]
    dict(release_old=1, release_kind=1, cfg=None),    # ... by r_ip_funcs_p[55]
    dict(release_old=1, old=0),                       # nothing to release
    dict(legacy=0),                                   # extended: DID update, r_ip_funcs_p[107]
    dict(legacy=0, release_old=1, release_kind=1, env118=0x0fff),
    dict(legacy=0, release_old=1, old=0, token=0xfffff000),
    dict(cfg=(1, 0x2e), desc=0x0000),                 # labelled: cfg[5] above 15 (line 831)
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
