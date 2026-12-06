/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"
#include "pp/pm.h"

extern uint8_t g_mesh_is_root, g_mesh_is_started;

/* The mesh power-save test reads a full word from this symbol. */
extern volatile uint32_t mesh_init_ps_word __asm__("g_mesh_init_ps_type");

extern void hal_pm_unblock_txq(void);
extern void pm_disable_sleep_delay_timer(void);
extern void pm_disable_active_timer(void);
extern void hal_disable_sta_tbtt(void);
extern void hal_set_sta_tsf_wakeup(uint32_t);
extern void hal_clear_sta_tsf_active_state(void);
extern void hal_disable_sta_beacon_filter(void);
extern void pm_coex_update_rx_beacon_pti(uint32_t);
extern void pm_dream(void);
extern void pm_set_state(uint32_t);
extern void ppProcessWaitingQueue(void);
extern void pm_wake_done(void);
extern void pm_coex_pwr_update(void);
extern void pm_on_coex_schm_status_config(uint32_t);
extern void pm_coex_schm_process_restart(void);
extern void pm_enable_disconnected_sleep_delay_timer(void);
extern uint32_t pm_update_by_connectionless_status(void);
extern uint32_t esp_mesh_get_running_active_duty_cycle(void);
extern uint32_t ieee80211_hostapd_beacon_txcb(void *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

extern float __floatundisf(uint64_t);
extern float __divsf3(float, float);
extern double __extendsfdf2(float);

static uint32_t pm_stop_impl(uint32_t entry_a0)
    __attribute__((__used__, __noinline__, __noclone__));

static uint32_t pm_stop_impl(uint32_t entry_a0)
{
    if (!g_pm.started)
        return entry_a0;

    hal_pm_unblock_txq();
    pm_disable_sleep_delay_timer();
    pm_disable_active_timer();
    hal_disable_sta_tbtt();
    hal_set_sta_tsf_wakeup(0);
    hal_clear_sta_tsf_active_state();

    if (g_pm_cfg.hw_beacon_filter)
        hal_disable_sta_beacon_filter();

    pm_coex_update_rx_beacon_pti(0);
    g_osi_funcs_p->_timer_disarm(&g_pm.dream_timer);

    uint8_t was_asleep = g_pm.state;
    g_pm.aid = 0;
    if (was_asleep != PM_STATE_WAKE) {
        pm_dream();
        pm_set_state(PM_STATE_WAKE);
        ppProcessWaitingQueue();
    }

    uint64_t total_sleep = g_pm.total_sleep_time;
    uint64_t now = (uint64_t)g_osi_funcs_p->_esp_timer_get_time();
    wifi_log(6, 4096, 3, "pm stop, total sleep time: %llu us / %llu us\n",
             total_sleep, now - g_pm.start_time);

    if (g_pm.probing)
        pm_wake_done();

    g_pm.dtim_period = 1;
    g_pm.wifi_slice = 1;
    g_pm.wake_deferred = 0;
    g_pm.beacon_monitor_lost_count = 0;
    g_pm.beacon_monitor_loss_threshold = 3;
    g_pm.probing = 0;
    g_pm.beacon_parsed = 0;
    g_pm.started = 0;
    g_pm.beacon_monitor_enable = 0;
    g_pm.beacon_monitor_loss_extension = 0;
    g_pm.reserved_1c1 = 0;
    g_pm.wake_after_coex_stop = 0;

    pm_coex_pwr_update();
    pm_on_coex_schm_status_config(0);
    if (g_osi_funcs_p->_coex_status_get() != 0)
        pm_coex_schm_process_restart();

    if (ptr_beacon_offset_funcs->deinit != NULL)
        ptr_beacon_offset_funcs->deinit();

    if (g_pm.disconnected_state != 0) {
        g_pm.disconnected_state = 2;
        if (g_pm.wake_refs == 0)
            pm_enable_disconnected_sleep_delay_timer();
    }

    uint32_t result = pm_update_by_connectionless_status();

    if (g_mesh_is_started != 0 && g_mesh_is_root == 0 &&
        mesh_init_ps_word != 0) {
        now = (uint64_t)g_osi_funcs_p->_esp_timer_get_time();

        uint64_t elapsed = now - g_pm.start_time;
        uint64_t logged_total = g_pm.total_sleep_time >> 20;
        uint32_t duty_cycle = esp_mesh_get_running_active_duty_cycle();

        float numerator = __floatundisf(g_pm.total_sleep_time);
        float denominator = __floatundisf(elapsed);
        double ratio = __extendsfdf2(__divsf3(numerator, denominator));

        wifi_log(6, 4096, 3, "(mesh)pm stop, sleep:%lld secs, total:%lld secs, current active set:%d, running:%.02f",
                 logged_total, elapsed >> 20, duty_cycle, ratio);
        result = ieee80211_hostapd_beacon_txcb(0);
    }

    g_pm_cfg.bss_max_idle_enable = 0;
    return result;
}

/* The inactive path returns the incoming a0 without modifying it. */
#ifndef __riscv
uint32_t pm_stop(void) { return pm_stop_impl(0); }
#else /* __riscv */
__attribute__((__naked__))
uint32_t pm_stop(void)
{
    __asm__("tail pm_stop_impl");
}
#endif /* __riscv */
