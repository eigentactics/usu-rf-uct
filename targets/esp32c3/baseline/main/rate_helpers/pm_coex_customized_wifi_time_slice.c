/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

/* Open a Wi-Fi slice of `duration` us from `start`: coex_slice_timer fires
   sleep_delay_time (1000 us while PM is stopped) before its end. */
void pm_coex_customized_wifi_time_slice(uint64_t start, uint64_t duration)
{
    uint64_t end = start + duration;

    g_pm.wifi_slice = 1;
    g_pm.wifi_slice_end = end;

    uint32_t advance = g_pm.started ? g_pm.sleep_delay_time : UINT32_C(1000);
    g_pm.coex_slice_deadline = end - advance;

    g_osi_funcs_p->_timer_disarm(&g_pm.coex_slice_timer);
    g_osi_funcs_p->_timer_arm_us(&g_pm.coex_slice_timer,
                                 (uint32_t)g_pm.coex_slice_deadline - (uint32_t)start,
                                 false);

    g_osi_funcs_p->_coex_wifi_request(1, 0, (uint32_t)duration);
}
