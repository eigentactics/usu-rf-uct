/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"
#include "pp/pm.h"

extern uint64_t __umoddi3(uint64_t, uint64_t);
extern uint32_t pm_coex_schm_overall_period_get(void);
extern uint32_t pm_handle_tbtt_interval(uint32_t, uint32_t);
extern void pm_update_at_next_beacon(void);

extern void hal_disable_sta_tbtt(void);
extern void hal_enable_sta_tbtt(void);
extern void hal_get_sta_tsf(uint32_t *, uint32_t *);
extern void hal_set_sta_tbtt(uint32_t, uint32_t, uint32_t, uint32_t,
                             uint32_t);
/* The original forwards the XLEN value left in a0 by this call. */
extern uint32_t hal_clear_sta_tsf_active_state(void);

/* Retail passes the whole 64-bit phase (a0/a1) to the sample hook and tests
   the full a0 of is_sampling. */
typedef void (*beacon_offset_sample64_fn)(uint64_t phase);
typedef uint32_t (*beacon_offset_query_fn)(void);

/* Reprogram the STA TBTT from a beacon timestamp when tbtt_update_pending
   is set; otherwise return the caller's a0. */
uint32_t pm_update_next_tbtt(uint32_t incoming_a0, const uint64_t *timestamp,
                             uint32_t requested_interval)
{
    if (!g_pm.tbtt_update_pending)
        return incoming_a0;

    g_pm.tbtt_update_pending = 0;
    uint32_t coex = g_osi_funcs_p->_coex_status_get();

    uint32_t advance = coex ? g_pm_cfg.coex_tbtt_ahead_time : g_pm_cfg.tbtt_ahead_time;
    g_pm.light_sleep_wake_ahead_time = g_pm_cfg.light_sleep_wake_ahead_time;
    g_pm.tbtt_ahead_time = advance;

    uint64_t phase = __umoddi3(*timestamp, g_pm.beacon_interval);

    if (g_pm.beacon_monitor_enable && !g_pm.tbtt_quick_wake && g_pm.started) {
        beacon_offset_sample64_fn sample =
            (beacon_offset_sample64_fn)(void (*)(void))ptr_beacon_offset_funcs->sample;
        if (sample != 0)
            sample(phase);
    }

    uint64_t next_tbtt = *timestamp + g_pm.beacon_offset - phase;

    beacon_offset_query_fn is_sampling =
        (beacon_offset_query_fn)(void (*)(void))ptr_beacon_offset_funcs->is_sampling;
    if (is_sampling != 0 && is_sampling() != 0)
        g_pm.tbtt_update_pending = 1;

    uint32_t interval;
    if (g_osi_funcs_p->_coex_status_get() != 0) {
        if (g_pm.on_channel) {
            uint32_t period = pm_coex_schm_overall_period_get();
            interval = pm_handle_tbtt_interval(period, requested_interval);
        } else {
            interval = g_pm.beacon_interval;
            pm_update_at_next_beacon();
        }
    } else if (g_pm.sleep_type == 1) {      /* WIFI_PS_MIN_MODEM */
        interval = pm_handle_tbtt_interval(g_pm.dtim_period, requested_interval);
    } else if (g_pm.sleep_type == 2) {      /* WIFI_PS_MAX_MODEM */
        interval = pm_handle_tbtt_interval(g_pm.listen_interval, requested_interval);
    } else {
        interval = g_pm.beacon_interval;
    }

    hal_disable_sta_tbtt();
    hal_enable_sta_tbtt();

    uint32_t tsf[2];
    hal_get_sta_tsf(&tsf[0], &tsf[1]);

    advance = g_pm.tbtt_ahead_time;
    uint64_t adjusted_tsf = (((uint64_t)tsf[1] << 32) | tsf[0]) + advance;
    uint64_t phase_now = __umoddi3(adjusted_tsf, g_pm.beacon_interval);
    g_pm.next_tbtt = adjusted_tsf + g_pm.beacon_offset - phase_now;

    hal_set_sta_tbtt((uint32_t)next_tbtt, (uint32_t)(next_tbtt >> 32),
                     interval, advance, g_pm.light_sleep_wake_ahead_time + advance);
    return hal_clear_sta_tsf_active_state();
}
