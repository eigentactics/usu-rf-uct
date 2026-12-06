/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint8_t g_mesh_is_started;
extern void **g_osi_funcs_p;

extern void sta_reset_beacon_timeout(void);
extern void pm_enable_keep_alive_timer(void);
extern uint32_t ppCheckTxIdle(uint32_t);
extern void pm_enable_sleep_delay_timer(void);
extern void pm_enable_disconnected_sleep_delay_timer(void);
extern uint32_t pm_check_state(void);
extern uint32_t pm_incr_coex_active_cnt(void);
extern uint32_t pm_enable_active_timer(void);

typedef uint64_t (*pm_time_fn)(void);
typedef uint32_t pm_word __attribute__((__may_alias__));

uint32_t pm_tx_data_done_process(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    volatile uint8_t *const pm = (volatile uint8_t *)&g_pm;

    if (arg0 != 0) {
        if (g_mesh_is_started == 0 || arg1 == 0)
            sta_reset_beacon_timeout();

        if (arg2 != 0) {
            volatile pm_word *const saved_lo =
                (volatile pm_word *)((uint8_t *)&g_pm +
                                     offsetof(struct pm, keep_alive_last_tx_time));
            volatile pm_word *const saved_hi =
                (volatile pm_word *)((uint8_t *)&g_pm +
                                     offsetof(struct pm, keep_alive_last_tx_time) + 4);

            uint64_t now = ((pm_time_fn)g_osi_funcs_p[66])();
            uint32_t lo = *saved_lo;
            uint32_t hi = *saved_hi;
            uint64_t saved = ((uint64_t)hi << 32) | lo;

            if (now - saved > UINT64_C(100000)) {
                pm_enable_keep_alive_timer();
                now = ((pm_time_fn)g_osi_funcs_p[66])();
                *saved_lo = (uint32_t)now;
                *saved_hi = (uint32_t)(now >> 32);
            }
        }
    }

    if (ppCheckTxIdle(1) == 0) {
        if (pm[offsetof(struct pm, started)] == 0)
            pm_enable_disconnected_sleep_delay_timer();
        else if (pm[offsetof(struct pm, state)] == PM_STATE_DREAM)
            pm_enable_sleep_delay_timer();
    }

    uint32_t a0 = pm_check_state();
    if (a0 != 0 && arg2 != 0) {
        /* Retail returns this call's a0 when the state is not WAKE. */
        a0 = pm_incr_coex_active_cnt();
        if (pm[offsetof(struct pm, wifi_slice)] == 0)
            pm[offsetof(struct pm, wake_deferred)] = 1;
        if (pm[offsetof(struct pm, state)] == PM_STATE_WAKE)
            return pm_enable_active_timer();
    }

    return a0;
}
