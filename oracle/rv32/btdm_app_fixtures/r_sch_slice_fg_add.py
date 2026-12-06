# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_sch_slice_fg_add (sch_slice.o, libbtdm_app.a, wave55).

(type, duration): ORs bit `type` into the activity bitmap sch_slice_env[0]; for type 2
(advertising, the only foreground type) stores the duration at sch_slice_env+4, otherwise
asserts; then tail-calls r_ip_funcs_p[455].

verifier-audit-02 section-btlld (P3): sch_slice_env was zero in every earlier case, so the
background bits 0 (scanning) and 1 (initiating) were never there to keep (see
r_sch_slice_bg_add.py for the bitmap's users). Cases: type 2 while scanning, initiating or
both; the duration an advertising interval budget in half-slots.
Domain: type 2, bitmap any subset of bits 0..1, duration 0x20..0x640."""
from btdm_app_fixtures import _bitfields as B
import wave55_callbacks as w55

SLICE = B.ARENA + w55.LAYOUT["sch_slice_env"][1]     # 0x412600


def cases(base):
    for bitmap, duration in ((0x01, 0x20), (0x02, 0x640), (0x03, 0xa0)):
        yield B.seeded(base, (2, duration), SLICE, bytes([bitmap]))
