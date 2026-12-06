/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

/* Only while neither connected PM nor disconnected PM is running. */
uint32_t pm_enable_sta_disconnected_power_management(uint32_t enable)
{
    if (g_pm.disconnected_state > PM_DISCONNECTED_ENABLED || g_pm.started)
        return 0;

    if (enable != 0) {
        g_pm.disconnected_state = PM_DISCONNECTED_ENABLED;
        return enable;
    }

    g_pm.disconnected_state = PM_DISCONNECTED_OFF;
    return 1;
}
