# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_sch_prog_end_isr_handler (sch_prog.o, libbtdm_app.a, wave56).

Appended sch_prog ring states (verifier-audit-02 section-btlld, P1): pending entries with
distinct frame callbacks at a non-zero read index, stale popped entries, a wrapped ring.
The states and their retail justification are in _sch_prog.py."""
from btdm_app_fixtures import _sch_prog


def cases(base):
    yield from _sch_prog.wave56_cases(base, end=True)
