/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern uint32_t pm_coex_schm_overall_period_get(void);
extern uint32_t hal_set_sta_tbtt_interval(uint32_t interval);
/* The RV32 tail call leaves the HAL call's result in a0. */
extern uint32_t pm_update_at_next_beacon(uint32_t a0);

uint32_t pm_set_next_tbtt(void)
{
    uint32_t result = g_osi_funcs_p->_coex_status_get();
    if (result == 0 || !g_pm.on_channel)
        return result;

    uint32_t saved_period = g_pm.coex_period;
    result = pm_coex_schm_overall_period_get();
    if (saved_period == result)
        return result;

    uint32_t period = pm_coex_schm_overall_period_get();
    g_pm.coex_period = (uint8_t)period;

    result = hal_set_sta_tbtt_interval(period * g_pm.beacon_interval);
    return pm_update_at_next_beacon(result);
}
