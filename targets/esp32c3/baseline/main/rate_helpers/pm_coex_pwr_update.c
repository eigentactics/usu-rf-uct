/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern uint32_t pm_coex_schm_overall_period_get(void);
/* Leaves a0 as it was entered (retail), so the status value is passed. */
extern uint32_t pm_update_at_next_beacon(uint32_t);

/* Tell coexistence how many beacon intervals Wi-Fi may sleep through.
 * Retail's a0 on return is defined on every path and reaches pm_scale_listen_interval,
 * ic_update_listen_interval and esp_wifi_update_listen_interval() (snowball 07): the period
 * getter's a0 when power management is not started, 0 when coexistence reports no status, and
 * otherwise the status itself, which the tail call to pm_update_at_next_beacon() leaves in a0. */
uint32_t pm_coex_pwr_update(void)
{
    const uint32_t sleep_type = g_pm.sleep_type;
    uint8_t coex_pwr = 0;

    if (sleep_type != 0 && g_pm.started)
        coex_pwr = g_pm_cfg.coex_pwr;
    g_pm.coex_pwr_active = coex_pwr;

    if (coex_pwr == 0)
        g_osi_funcs_p->_coex_schm_flexible_period_set(1);
    else if (sleep_type == 2)   /* WIFI_PS_MAX_MODEM: every listen interval */
        g_osi_funcs_p->_coex_schm_flexible_period_set((uint8_t)g_pm.listen_interval);
    else if (sleep_type == 1)   /* WIFI_PS_MIN_MODEM: every DTIM */
        g_osi_funcs_p->_coex_schm_flexible_period_set(g_pm.dtim_period);

    uint32_t period = pm_coex_schm_overall_period_get();
    uint8_t started = g_pm.started;
    g_pm.coex_period = (uint8_t)period;
    if (!started)
        return period;
    uint32_t status = g_osi_funcs_p->_coex_status_get();
    if (status == 0)
        return 0;
    return pm_update_at_next_beacon(status);
}
