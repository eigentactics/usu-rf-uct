# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_adv_scan_rsp_data_set (lld_adv.o, lib_esp32c3_family, wave54).

(adv, length, data, release_old, release_kind): the scan-response twin of
r_lld_adv_adv_data_set (that module's fixture, with descriptor 9 adv + 1).
- Legacy activity (env +116 bit 4, +0x22..+0x46): release_old reads the old data pointer
  of descriptor d = 14 (9 adv + 1) (+0x62..+0x76); the header type nibble becomes 4,
  the length byte length + 6, the data pointer is stored and the link word keeps bit 15
  (+0x7e..+0x156). r_modules_funcs_p[104](2) (+0x15a..+0x16c) returns the coexistence
  configuration or NULL. With one (and log level > 2, ets_printf(.LC4, cfg[4], cfg[5])
  at +0x16e..+0x190), descriptor word +10 gets cfg[5] in bits 8..11 (`lui a5,0xf`
  check at +0x198..+0x1a0, line 831 asserts and continues) and then cfg[4] at bit 12:
  `lui s8,0xfffff` (+0x1c8), `addi s8,s8,-1` (+0x214), `and s0,s0,s8` (+0x218): only
  bit 12 is cleared, bits 13..15 are kept. No assertion guards cfg[4].
- Extended activity (+0x26e..+0x2d4): r_osi_funcs_p[34] supplies the DID (env +118 keeps
  its SID, +0x280..+0x28e), +132 length, +128 data, r_ip_funcs_p[107](env[135]);
  release_old reads descriptor 9 adv + 2.
- A non-zero old pointer is released by r_ip_funcs_p[55] (release_kind) or [54].
Model, observation and domain: as r_lld_adv_adv_data_set.py.
Bug #72: the C cleared bits 12..15 (`& 0x0fff`) before or-ing cfg[4] << 12."""
from btdm_app_fixtures import r_lld_adv_adv_data_set as D

EXTRA_COMPARE = D.EXTRA_COMPARE
CALLBACK_EFFECTS = D.CALLBACK_EFFECTS


def cases(base):
    for sc in D.SCENARIOS:
        yield D._case(base, first_desc=1, **{k: v for k, v in sc.items() if k != "mode3"})
