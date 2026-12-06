/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "pp/hal_tsf.h"
#include "pp/pm.h"

extern uint64_t hal_get_time_to_sta_next_tbtt(void);

uint8_t hal_is_sta_tsf_active(void)
{
    if (g_pm.started == 0)
        return 0;

    volatile uint32_t *const reg = &WIFI_MAC_REG32(WIFI_TSF_CFG2_REG(0));
    uint32_t value = *reg;
    *reg = value | 1u;

    uint32_t pm48, cfg48, pm44;
    memcpy(&pm48, &g_pm.light_sleep_wake_ahead_time, sizeof pm48);
    memcpy(&cfg48, (const uint8_t *)&g_pm_cfg + 48, sizeof cfg48);
    memcpy(&pm44, &g_pm.tbtt_ahead_time, sizeof pm44);
    uint32_t threshold = pm48 + cfg48 + pm44;

    uint64_t remaining = hal_get_time_to_sta_next_tbtt();
    return (uint8_t)(remaining < (uint64_t)threshold);
}
