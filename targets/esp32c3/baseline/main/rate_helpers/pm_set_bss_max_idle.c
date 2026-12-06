/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

/* period: the AP's BSS max idle period in 1000-TU units; 0 disables. */
void pm_set_bss_max_idle(uint16_t period)
{
    if (period == 0) {
        g_pm_cfg.bss_max_idle_enable = 0;
        return;
    }

    g_pm_cfg.bss_max_idle_enable = 1;
    g_pm_cfg.bss_max_idle_period = period;
    g_pm_cfg.bss_max_idle_margin = period <= 3 ? 500000 : 2000000;
}
