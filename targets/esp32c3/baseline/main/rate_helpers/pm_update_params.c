/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern void hal_get_sta_tsf(uint32_t *low, uint32_t *high);
extern uint64_t __umoddi3(uint64_t dividend, uint64_t divisor);
extern void hal_set_sta_tbtt_ahead_time(uint32_t time);
extern void hal_set_sta_light_sleep_wake_ahead_time(uint32_t time);
extern void hal_timer_update_by_rtc(uint32_t timer, uint32_t calibration);
extern uint32_t pm_coex_schm_overall_period_get(void);
extern void pm_update_at_next_beacon(void);
extern void pm_go_to_wake(uint32_t arg0, uint32_t arg1);

uint32_t pm_update_params(void)
{
    if (g_pm.tbtt_index == 0) {
        uint32_t low, high;
        hal_get_sta_tsf(&low, &high);

        uint64_t tsf = ((uint64_t)high << 32) | low;
        uint64_t adjusted = tsf + g_pm.tbtt_ahead_time;
        uint64_t target = adjusted + g_pm.beacon_offset;
        target -= __umoddi3(adjusted, g_pm.beacon_interval);

        g_pm.next_tbtt = target;
    }

    uint32_t tbtt_ahead;
    if (g_osi_funcs_p->_coex_status_get() == 0) {
        g_pm.min_active_time = g_pm_cfg.sleep_min_active_time;
        tbtt_ahead = g_pm_cfg.tbtt_ahead_time;
    } else {
        uint32_t period;
        if (g_pm.coex_pwr_active)
            period = g_pm_cfg.sleep_min_active_time;
        else
            period = pm_coex_schm_overall_period_get() * g_pm.beacon_interval;
        g_pm.min_active_time = period;
        tbtt_ahead = g_pm_cfg.coex_tbtt_ahead_time;
    }

    uint32_t wake_ahead = g_pm_cfg.light_sleep_wake_ahead_time;
    if (g_pm.tbtt_ahead_time != tbtt_ahead ||
        g_pm.light_sleep_wake_ahead_time != wake_ahead) {
        g_pm.tbtt_ahead_time = tbtt_ahead;
        g_pm.light_sleep_wake_ahead_time = wake_ahead;
        hal_set_sta_tbtt_ahead_time(tbtt_ahead);
        hal_set_sta_light_sleep_wake_ahead_time(g_pm.light_sleep_wake_ahead_time +
                                                g_pm.tbtt_ahead_time);
    }

    if (g_osi_funcs_p->_slowclk_cal_get() != g_pm.slowclk_cal) {
        uint32_t calibration = g_osi_funcs_p->_slowclk_cal_get();
        g_pm.slowclk_cal = calibration;
        hal_timer_update_by_rtc(1, calibration);
    }

    uint32_t status = g_osi_funcs_p->_coex_status_get();
    if (status != g_pm.coex_status) {
        pm_update_at_next_beacon();
        if (g_pm.coex_status == 1 && g_pm.sleep_type == 0 /* WIFI_PS_NONE */) {
            g_pm.wake_after_coex_stop = 1;
            pm_go_to_wake(0, 0);
        }

        status = g_osi_funcs_p->_coex_status_get();
        g_pm.coex_status = (uint8_t)status;
    }

    return status;
}
