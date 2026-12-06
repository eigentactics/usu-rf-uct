/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

typedef void (*tx_callback_t)(void);

extern void *pm_attach_memset(void *, int, size_t) __asm__("memset");
extern void pm_set_state(uint32_t);
extern void ppRegisterTxCallback(tx_callback_t, uint32_t, void *);
extern void pm_send_sleep_null_cb(void);
extern void pm_send_wake_null_cb(void);
extern void pm_dream_timeout(void *);
extern void pm_active_timeout(void *);
extern void pm_sleep_delay_timeout(void *);
extern void pm_coex_slice_wifi_timeout(void *);
extern void pm_disconnected_sleep_delay_timeout(void *);
extern void pm_connectionless_wake_interval_timeout(void *);
extern void pm_connectionless_wake_window_timeout(void *);
extern void pm_beacon_monitor_timeout(void *);
extern void pm_keep_alive_timeout(void *);
extern void pm_coex_restart_timeout(void *);
extern void hal_set_sta_tsf_wakeup(uint32_t);
extern void hal_clear_sta_tsf_active_state(void);

/* _wifi_clock_disable is void; pm_attach() returns what it leaves in a0. */
typedef uint32_t (*osi_a0_fn)(void);

uint32_t pm_attach(void)
{
    pm_attach_memset(&g_pm, 0, sizeof g_pm);
    g_pm.sleep_type = 1;            /* WIFI_PS_MIN_MODEM */
    pm_set_state(PM_STATE_WAKE);

    g_pm.tbtt_ahead_time = g_pm_cfg.tbtt_ahead_time;
    g_pm.light_sleep_wake_ahead_time = g_pm_cfg.light_sleep_wake_ahead_time;
    g_pm.dtim_period = 1;
    g_pm.beacon_timeout = g_pm_cfg.beacon_timeout;
    g_pm.beacon_interval = UINT32_C(102400);
    g_pm.listen_interval = 1;
    g_pm.min_active_time = g_pm_cfg.sleep_min_active_time;
    g_pm.sleep_delay_time = g_pm_cfg.sleep_delay_time;
    g_pm.beacon_monitor_lost_count = 0;
    g_pm.beacon_monitor_loss_threshold = 3;
    g_pm.dream_time = g_pm_cfg.sleep_wait_broadcast_data_time;
    g_pm.coex_period = 1;
    g_pm.wifi_slice = 1;
    g_pm.wake_deferred = 0;
    g_pm.on_channel = 1;
    g_pm.reserved_48 = 0;
    g_pm.noise_check_enabled = 0;
    g_pm.beacon_monitor_loss_extension = 0;
    g_pm.beacon_monitor_delta_intr_early = 0;
    g_pm.beacon_monitor_delta_loss_timeout = 0;
    g_pm.tbtt_quick_wake = 0;

    ppRegisterTxCallback(pm_send_sleep_null_cb, 5, NULL);
    ppRegisterTxCallback(pm_send_wake_null_cb, 6, NULL);

    g_osi_funcs_p->_timer_setfn(&g_pm.dream_timer, pm_dream_timeout, NULL);
    g_osi_funcs_p->_timer_setfn(&g_pm.active_timer, pm_active_timeout, NULL);
    g_osi_funcs_p->_timer_setfn(&g_pm.sleep_delay_timer, pm_sleep_delay_timeout, NULL);
    g_osi_funcs_p->_timer_setfn(&g_pm.coex_slice_timer, pm_coex_slice_wifi_timeout, NULL);
    g_osi_funcs_p->_timer_setfn(&g_pm.disconnected_sleep_delay_timer,
                                pm_disconnected_sleep_delay_timeout, NULL);
    g_osi_funcs_p->_timer_setfn(&g_pm.connectionless_wake_interval_timer,
                                pm_connectionless_wake_interval_timeout, NULL);
    g_osi_funcs_p->_timer_setfn(&g_pm.connectionless_wake_window_timer,
                                pm_connectionless_wake_window_timeout, NULL);
    g_osi_funcs_p->_timer_setfn(&g_pm.beacon_monitor_timer, pm_beacon_monitor_timeout, &g_pm);
    g_osi_funcs_p->_timer_setfn(&g_pm.keep_alive_timer, pm_keep_alive_timeout, NULL);
    g_osi_funcs_p->_timer_setfn(&g_pm.coex_restart_timer, pm_coex_restart_timeout, NULL);

    g_pm.connectionless_window_time = 0;
    g_pm.disconnected_state = PM_DISCONNECTED_OFF;
    g_pm.connectionless_wake_interval = 0;
    g_osi_funcs_p->_wifi_clock_enable();

    hal_set_sta_tsf_wakeup(0);
    hal_clear_sta_tsf_active_state();

    uint32_t result = ((osi_a0_fn)(void (*)(void))g_osi_funcs_p->_wifi_clock_disable)();
    g_pm.reconnect_policy_clear = 1;
    g_pm.attached = 1;
    return result;
}
