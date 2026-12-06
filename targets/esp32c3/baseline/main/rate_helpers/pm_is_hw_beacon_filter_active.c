/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

uint8_t pm_is_hw_beacon_filter_active(void)
{
    if (!g_pm.started)
        return 0;
    return g_pm_cfg.hw_beacon_filter;
}
