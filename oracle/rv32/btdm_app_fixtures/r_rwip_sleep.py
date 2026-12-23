# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_rwip_sleep (rwip_driver.o, libbtdm_app.a, wave56).

(): the controller's sleep decision. When rwip_env +22 bit 0 is clear it asks the kernel
(r_modules_funcs_p[312/4], r_ke_sleep_check, result 0 or 1) whether it may sleep; on 0 it
records error 2 in btdm_slp_err and returns 0, on 1 it goes on to the configuration and
sleep-enable checks.

bt-cases (2026-12-22): every generic case that passed the kernel check received the arena
fill from r_ke_sleep_check, which screen (i) labels (results 0 and 1). The callee is
uncoupled for this body (btdm_stub_coupling.json). These cases are generic case 0 with each
result; the rest of the generic case (rwip_env, the configuration) is unchanged.
Domain: kernel results 0 and 1."""
from btdm_app_fixtures import case_memory

SCENARIOS = (1, 0)   # r_ke_sleep_check result


def cases(base):
    args, mem = base[0]
    for ke in SCENARIOS:
        yield args, case_memory(bytes(mem), getattr(mem, "overlay", ()), {"mod_slot_312": ke})
