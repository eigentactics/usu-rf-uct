/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "pp/pm.h"

extern uint32_t hal_set_sta_light_sleep_wake_ahead_time(uint32_t);

void ic_update_light_sleep_wake_ahead_time(uint32_t wake_ahead)
{
    uint32_t cfg_offset;
    uint32_t pm_offset;

    if (g_pm.started == 0)
        return;

    memcpy(&cfg_offset, (const uint8_t *)&g_pm_cfg + 44, sizeof cfg_offset);
    wake_ahead += cfg_offset;
    memcpy(&g_pm.light_sleep_wake_ahead_time, &wake_ahead, sizeof wake_ahead);

    memcpy(&pm_offset, &g_pm.tbtt_ahead_time, sizeof pm_offset);
    memcpy(&g_pm_cfg.light_sleep_wake_ahead_time,
           &wake_ahead, sizeof wake_ahead);

    (void)hal_set_sta_light_sleep_wake_ahead_time(wake_ahead + pm_offset);
}
