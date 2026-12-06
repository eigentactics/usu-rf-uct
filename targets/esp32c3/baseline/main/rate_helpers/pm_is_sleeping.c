/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

uint8_t pm_is_sleeping(void)
{
    if (g_pm.state == PM_STATE_SLEEP)
        return 1;
    return g_pm.disconnected_state == 3;
}
