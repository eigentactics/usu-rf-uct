# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_sch_slice_bg_remove (sch_slice.o, libbtdm_app.a, wave55).

(type): clears bit `type` of the activity bitmap sch_slice_env[0] and recomputes the slices
(r_ip_funcs_p[455] = r_sch_slice_compute).

verifier-audit-02 section-btlld (P3): sch_slice_env was zero in every earlier case (wave55
zero_41 for r_sch_*), so no other activity's bit was there to keep. The bitmap's users
(through r_ip_funcs_ro: 0x714 bg_add, 0x718 bg_remove, 0x720 fg_add) are: background bit 0
scanning (lld_scan.o +0x1ea `li a0,0` before bg_add, +0x7c/+0xf0/+0x13e before bg_remove),
background bit 1 initiating (lld_init.o +0x24a before bg_add, +0x7a/+0xde/+0x39a before
bg_remove) and foreground bit 2 advertising (r_sch_slice_fg_add asserts for any other
type). Scanning, initiating and advertising run concurrently, so each bit is cleared while the
others are. Domain: type 0 or 1, bitmap any subset of bits 0..2."""
from btdm_app_fixtures import _bitfields as B
import wave55_callbacks as w55

SLICE = B.ARENA + w55.LAYOUT["sch_slice_env"][1]     # 0x412600

SCENARIOS = ((0, 0x03), (0, 0x07), (1, 0x03), (1, 0x06))


def cases(base):
    for kind, bitmap in SCENARIOS:
        yield B.seeded(base, (kind,), SLICE, bytes([bitmap]))
