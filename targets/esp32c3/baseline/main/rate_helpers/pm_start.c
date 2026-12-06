/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"
#include "pp/pm.h"

extern void *g_offchan_ready_cb;
extern void *g_offchan_ready_ctx;

/* Use the external memcpy symbol without compiler builtin substitution. */
extern void *pm_start_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_gpio_debug(uint32_t, uint32_t);

extern void pm_scale_listen_interval(void);
extern void hal_set_sta_tsf_wakeup(uint32_t);
extern void dbg_lmac_ps_statis_reset(void);
extern void pm_update_next_tbtt(uint32_t, uint64_t *, uint32_t);
extern uint32_t pm_coex_update_rx_beacon_pti(uint32_t);
extern void hal_set_rx_beacon_time(uint32_t, uint32_t);
extern void pm_beacon_monitor_init(void);
extern void pm_enable_active_timer(void);
extern void pm_on_coex_schm_status_config(uint32_t);
extern uint32_t pm_update_by_connectionless_status(void);

/*
 * cnx_sta_pm passes the joined node's AID (masked to 14 bits), macaddr,
 * beacon interval in TUs and its timestamp words.
 */
uint32_t pm_start(uint32_t ifx, uint32_t aid, const uint8_t *bssid,
                  uint32_t beacon_tu, uint32_t arg4, uint32_t tsf_lo,
                  uint32_t tsf_hi)
{
    if (g_pm.started)
        return ifx;

    if (ptr_beacon_offset_funcs->init != NULL)
        ptr_beacon_offset_funcs->init();

    wifi_log(6, 0x1000, 3, "pm start, type: %d\n", g_pm.sleep_type);

    g_pm.on_channel = 1;
    g_pm.probing = 0;
    g_pm.aid = (uint16_t)aid;
    g_pm.reserved_1c0 = 0;
    g_pm.ifx = (uint8_t)ifx;
    pm_start_memcpy(g_pm.bssid, bssid, sizeof g_pm.bssid);

    g_pm.total_sleep_time = 0;
    g_pm.wake_null_pending = 0;
    g_pm.sleep_null_pending = 0;
    g_pm.sending_keep_alive = 0;
    g_pm.wake_null_retries = 0;
    g_pm.sleep_null_retries = 0;
    g_pm.reserved_48 = 0;
    g_pm.coex_active_count = 0;

    g_pm.start_time = (uint64_t)g_osi_funcs_p->_esp_timer_get_time();
    g_pm.sleep_start_time = (uint64_t)g_osi_funcs_p->_esp_timer_get_time();
    g_pm.wake_start_time = (uint64_t)g_osi_funcs_p->_esp_timer_get_time();
    g_pm.reserved_58 = (uint64_t)g_osi_funcs_p->_esp_timer_get_time();

    g_pm.beacon_interval = beacon_tu != 0 ? beacon_tu << 10 : UINT32_C(102400);
    if (g_osi_funcs_p->_coex_status_get() != 0)
        g_osi_funcs_p->_coex_schm_interval_set(g_pm.beacon_interval / 100u);

    g_pm.dtim_period = 1;
    pm_scale_listen_interval();
    g_pm.wifi_slice = 1;
    g_pm.wake_deferred = 0;
    g_pm.send_wake_null_on_channel = 0;
    g_pm.coex_status = (uint8_t)g_osi_funcs_p->_coex_status_get();

    g_pm.wake_after_coex_stop = 0;
    g_pm.last_tsf = ((uint64_t)tsf_hi << 32) | tsf_lo;
    g_pm.tbtt_update_pending = 1;
    hal_set_sta_tsf_wakeup(1);

    g_pm.last_tbtt_time = 0;
    g_pm.beacon_duration = 0;
    g_pm.beacon_drop_active = 0;
    dbg_lmac_ps_statis_reset();

    uint64_t tbtt = ((uint64_t)tsf_hi << 32) | tsf_lo;
    pm_update_next_tbtt(arg4, &tbtt, 0);

    uint32_t pti = pm_coex_update_rx_beacon_pti(1);
    hal_set_rx_beacon_time(g_pm.beacon_timeout, g_pm_cfg.mt_time);
    wifi_log(1, 1, 3, "set rx beacon pti, rx_bcn_pti: %d, bcn_timeout: %d, mt_pti: %d, mt_time: %d",
             pti, g_pm.beacon_timeout, pti, g_pm_cfg.mt_time);

    pm_beacon_monitor_init();
    pm_enable_active_timer();
    pm_on_coex_schm_status_config(4);

    uint8_t disconnected = g_pm.disconnected_state;
    g_pm.reconnect_policy_clear = 1;
    if (disconnected != 0)
        g_pm.disconnected_state = 1;

    wifi_gpio_debug(3, 1);
    wifi_gpio_debug(4, 1);
    wifi_gpio_debug(5, 0);

    g_pm.started = 1;
    g_pm.reserved_21e = 0;
    g_pm.force_return_home_chan = 0;
    g_offchan_ready_cb = NULL;
    g_offchan_ready_ctx = NULL;

    return pm_update_by_connectionless_status();
}
