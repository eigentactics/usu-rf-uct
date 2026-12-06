/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern uint32_t hal_timer_update_by_rtc(uint32_t, uint32_t);

uint32_t pm_update_tsf_tick_interval(void)
{
    uint32_t previous = g_pm.slowclk_cal;
    uint32_t current = g_osi_funcs_p->_slowclk_cal_get();

    if (current == previous)
        return current;

    current = g_osi_funcs_p->_slowclk_cal_get();
    g_pm.slowclk_cal = current;
    return hal_timer_update_by_rtc(1, current);
}
