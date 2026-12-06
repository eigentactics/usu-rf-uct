/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/debug.h"
#include "pp/pm.h"

extern uint64_t __umoddi3(uint64_t dividend, uint64_t divisor);

/* Fold a beacon timestamp's offset within the beacon interval into the
   running average g_pm_cnt.bcndly. */
uint32_t pm_beacon_timestamp_statistic(const uint64_t *timestamp)
{
    if (timestamp == 0)
        return 0;

    uint32_t remainder = (uint32_t)__umoddi3(*timestamp, g_pm.beacon_interval);
    uint32_t previous = g_pm_cnt.bcndly;
    uint32_t count = g_pm_cnt.beacon;
    uint32_t delta = remainder - previous;

    /* RV32 DIVU returns all ones for a zero divisor. */
    uint32_t result = previous + (count == 0 ? UINT32_MAX : delta / count);
    g_pm_cnt.bcndly = result;
    return result;
}
