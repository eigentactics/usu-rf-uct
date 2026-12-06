/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"
#include "pp/pm.h"

/* Model the a0 values passed to and returned from the HAL calls. */
extern uint32_t hal_disable_sta_beacon_filter(uint32_t);
extern uint32_t hal_set_sta_beacon_filter(uint32_t);
extern uint32_t hal_enable_sta_beacon_filter(uint32_t);

uint32_t pm_set_beacon_filter(uint32_t arg)
{
    uint32_t now = *(volatile const uint32_t *)(uintptr_t)WIFI_MAC_CLOCK_REG;

    if (arg != 0) {
        uint32_t elapsed = now - g_pm.beacon_filter_time;

        if (elapsed > g_pm_cfg.beacon_filter_timeout)
            return hal_disable_sta_beacon_filter(arg);
        return arg;
    }

    g_pm.beacon_filter_time = now;
    if (g_pm.tbtt_update_pending != 0)
        return hal_disable_sta_beacon_filter(arg);

    if (g_pm.on_channel == 0 || g_pm.probing != 0)
        return arg;

    /* The filter matches our association ID. */
    uint32_t result = hal_set_sta_beacon_filter(g_pm.aid);
    return hal_enable_sta_beacon_filter(result);
}
