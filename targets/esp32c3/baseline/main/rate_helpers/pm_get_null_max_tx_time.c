/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/mac_regs.h"
#include "pp/pm.h"

extern uint8_t pm_coex_schm_overall_period_get(void);

/* Retail leaves its own arguments in a0/a1 when it calls _coex_status_get,
   and the schedule period in a0 for _esp_timer_get_time, whose low word it
   uses. */
typedef uint32_t (*coex_status_a0_fn)(uint32_t, uint32_t);
typedef uint32_t (*timer_get_time_a0_fn)(uint32_t);

uint32_t pm_get_null_max_tx_time(uint32_t mode, uint32_t start_time)
{
    coex_status_a0_fn coex_status =
        (coex_status_a0_fn)(void (*)(void))g_osi_funcs_p->_coex_status_get;
    uint32_t default_time = g_pm.beacon_interval;

    if (coex_status(mode, start_time) == 0 ||
        g_pm.started != 1 || g_pm.on_channel != 1)
        return default_time;

    if (mode != 0)
        return g_pm.reserved_21f ? UINT32_C(5000) : (uint32_t)g_pm.coex_period_rest;

    uint32_t now = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    uint32_t period = pm_coex_schm_overall_period_get();
    timer_get_time_a0_fn get_time =
        (timer_get_time_a0_fn)(void (*)(void))g_osi_funcs_p->_esp_timer_get_time;
    uint32_t period_unit = g_pm.beacon_interval;
    uint32_t rest = (uint32_t)g_pm.coex_period_rest;
    uint32_t elapsed = now - start_time;
    uint32_t phase = get_time(period);
    uint32_t limit = (uint32_t)g_pm.coex_slice_deadline;

    if (phase < limit && elapsed < period * period_unit - rest)
        elapsed = elapsed + limit - phase;

    return elapsed;
}
