/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

uint8_t pm_beacon_miss_exceeded_wakeup_disabled(void)
{
    uint8_t mode = g_pm_cfg.beacon_drop;

    if (mode == WIFI_BEACON_DROP_FORCED)
        return 1;
    if (mode == WIFI_BEACON_DROP_AUTO)
        return g_pm.beacon_drop_active & 1u;
    return 0;
}
