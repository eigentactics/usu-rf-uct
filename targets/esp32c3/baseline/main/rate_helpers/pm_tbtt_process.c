/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/debug.h"
#include "pp/mac_regs.h"
#include "pp/pm.h"

extern void **g_osi_funcs_p;

extern void pm_check_state(void);
extern void hal_pm_unblock_txq(void);
extern uint32_t hal_clear_sta_tsf_active_state(void);
extern void pm_save_tbtt_info(struct pm *);
extern uint32_t pm_enable_beacon_monitor_timer(struct pm *);
extern uint32_t pm_beacon_monitor_tbtt_allowed(struct pm *);
extern uint32_t pm_coex_schm_overall_period_get(void);
extern void pm_beacon_monitor_tbtt_start(struct pm *);
extern void wifi_gpio_debug(uint32_t, uint32_t);
extern void pm_dream(void);
extern void pm_coex_tbtt_process(uint64_t);
extern void pm_noise_check(void);
extern uint32_t pm_mesh_set_next_tbtt(void);
extern void pm_set_next_tbtt(void);
extern void pm_go_to_wake(uint32_t, uint32_t);
extern void pm_update_params(void);
extern void pm_update_by_connectionless_status(void);

typedef uint64_t (*osi_time_fn)(void);
typedef void (*osi_timer_fn)(void *);
typedef uint32_t (*osi_query_fn)(void);

static uint32_t osi_query_400(void)
{
    return ((osi_query_fn)g_osi_funcs_p[400 / 4])();
}

uint32_t pm_tbtt_process(void)
{
    /* Retail loads and stores each field separately; the volatile views
       keep those accesses. */
    volatile struct pm *const pm = &g_pm;
    volatile struct pm_ps_statis *const cnt = &g_pm_cnt;

    uint64_t entry_time = ((osi_time_fn)g_osi_funcs_p[264 / 4])();

    pm_check_state();
    if (pm->started == 0) {
        /* _timer_disarm */
        ((osi_timer_fn)g_osi_funcs_p[228 / 4])(&g_pm.coex_slice_timer);
        pm->wifi_slice = 1;
        hal_pm_unblock_txq();
        return hal_clear_sta_tsf_active_state();
    }

    uint8_t previous_awaiting = pm->awaiting_beacon;
    pm->awaiting_beacon = 1;
    pm_save_tbtt_info(&g_pm);

    if (pm_enable_beacon_monitor_timer(&g_pm) == 0) {
        if (pm->beacon_monitor_enable == 0 || pm->tbtt_quick_wake != 0 ||
            pm->started == 0 || pm_beacon_monitor_tbtt_allowed(&g_pm) != 0) {
            if (osi_query_400() != 0 &&
                pm_coex_schm_overall_period_get() != 1) {
                pm_beacon_monitor_tbtt_start(&g_pm);
            }
        }
    }

    wifi_gpio_debug(0, 2);
    if (pm->state == PM_STATE_SLEEP) {
        pm_dream();
        uint32_t count = cnt->tbttdrm;
        pm->rx_buffered = 0;
        cnt->tbttdrm = count + 1;
    }

    if ((previous_awaiting == 0 &&
         (osi_query_400() == 0 || pm->reserved_21d == 0)) ||
        pm->on_channel == 0) {
        uint32_t stamp = *(volatile uint32_t *)(uintptr_t)WIFI_MAC_CLOCK_REG;
        volatile uint32_t *last = (volatile uint32_t *)&pm->last_tbtt_time;
        last[1] = 0;
        last[0] = stamp;
    }

    pm->tbtt_count = (uint16_t)(pm->tbtt_count + 1u);
    volatile uint32_t *const tbtt = &g_pm_cnt.tbtt;
    *tbtt = *tbtt + 1u;
    pm_coex_tbtt_process(entry_time);
    pm_noise_check();

    uint32_t mesh_result = pm_mesh_set_next_tbtt();
    if (mesh_result != 0)
        return mesh_result;

    pm_set_next_tbtt();
    if (pm->tbtt_quick_wake != 0 && pm->on_channel != 0 && pm->probing == 0)
        pm_go_to_wake(0, 0);

    pm_update_params();
    if (pm->connectionless_interval_armed == 0)
        pm_update_by_connectionless_status();

    return hal_clear_sta_tsf_active_state();
}
