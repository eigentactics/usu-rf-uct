# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_ke_event_clear (ke_event.o, libbtdm_app.a, wave55).

(event): clears bit `event` of the kernel event field ke_event_env[0] (a read-modify-write
inside the r_osi_funcs_p[5]/[6] critical section), asserting for event > 14.

verifier-audit-02 section-btlld (P3): ke_event_env was zero in every earlier case (wave55
zero_41 for r_ke_*), so the other events' pending bits were never there to keep. The
field holds one bit per kernel event type 0..14 (r_ke_event_callback_set registers up to 15
callbacks; r_ke_event_schedule serves one pending event per pass), so other events are
routinely pending when one is cleared. Cases: events 0, 2, 9 and 14 cleared with other events
pending, and one event that is not pending.
Domain: event 0..14, pending field any subset of bits 0..14."""
from btdm_app_fixtures import _bitfields as B
import wave55_callbacks as w55

EVENTS = B.ARENA + w55.LAYOUT["ke_event_env"][1]     # 0x411600


def cases(base):
    for event, pending in ((2, 0x0105), (0, 0x7fff), (14, 0x4018), (9, 0x0041)):
        yield B.seeded(base, (event,), EVENTS, B.word(pending))
