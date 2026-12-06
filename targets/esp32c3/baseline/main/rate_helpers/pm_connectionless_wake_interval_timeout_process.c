/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint64_t hal_get_time_to_sta_next_tbtt(void);
extern uint32_t pm_update_by_connectionless_status(void);

uint32_t pm_connectionless_wake_interval_timeout_process(void)
{
    const uint8_t started = g_pm.started;
    g_pm.connectionless_interval_armed = 0;

    /* Skip the update when the next TBTT comes sooner than a wake
       interval; pm_tbtt_process() runs it instead. */
    if (started != 0) {
        const uint64_t time_to_tbtt = hal_get_time_to_sta_next_tbtt();

        if (time_to_tbtt < g_pm.connectionless_wake_interval * UINT32_C(1000))
            return (uint32_t)time_to_tbtt;
    }

    return pm_update_by_connectionless_status();
}
