/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern uint32_t s_current_scan_duration;
extern uint32_t s_max_scan_duration;
extern uint32_t s_current_channel_duration;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int pm_is_open(void);
extern void pm_on_coex_schm_status_config(uint32_t);
extern void pm_on_coex_schm_process_restart(void);
extern uint8_t *sta_get_owe_data(void);
extern int check_bss_queue(const void *);
extern void *cnx_rc_search(const void *);
extern void scan_done(uint32_t, uint32_t);
extern int pm_is_force_return_home_chan(void);
extern void sta_reset_beacon_timeout(void);
extern void scan_next_channel(void);
extern void pm_coex_customized_wifi_time_slice(uint32_t, uint32_t,
                                               uint32_t, uint32_t);
extern void pm_coex_update_wifi_time_slice_state(uint32_t, uint32_t, uint32_t);
extern void chm_return_home_channel(void);
extern void pm_on_channel(void);
extern void scan_flush_all_tx_buf(uint32_t);

/*
 * Kept as an out-of-line helper so the body compiles to the same code: the
 * fixture does not yet discriminate every branch of this function.
 */
static uint32_t scan_load_u32(const void *address)
{
    uint32_t value;
    memcpy(&value, address, sizeof value);
    return value;
}

/* chm_start_op() end callback: the dwell on the current scan channel ended. */
void scan_op_end(uint32_t operation, uint32_t status)
{
    const struct net80211_vap *sta =
        (const struct net80211_vap *)(uintptr_t)scan_load_u32(&g_ic.sta_vif);
    int pm_open;
    struct net80211_scan *scan;
    uint8_t state;
    uint32_t type;
    int return_home;
    uint32_t home_delay;

    wifi_log(1, 8, 4, "scan end: arg=%p, status=%d, ss_state=0x%x",
             (unsigned)operation, (unsigned)status, (unsigned)g_scan->ss_state);

    pm_open = pm_is_open();
    pm_on_coex_schm_status_config((uint32_t)pm_open << 2);
    if (g_osi_funcs_p->_coex_status_get() && !pm_open)
        pm_on_coex_schm_process_restart();

    scan = g_scan;
    state = scan->ss_state;
    if (state & NET80211_SCAN_SS_CHAN_PENDING)
        scan->ss_state = (uint8_t)(state & ~NET80211_SCAN_SS_CHAN_PENDING);
    else if (state & NET80211_SCAN_SS_ON_CHANNEL)
        scan->ss_state = (uint8_t)(state & ~NET80211_SCAN_SS_ON_CHANNEL);

    if (g_wifi_nvs->sta_scan_method == 0 && scan->just_scan == 0) {
        /* WIFI_FAST_SCAN: stop at the first matching AP. */
        int finish = 0;
        struct wifi_owe_transition_data *owe;

        if (scan->ss_state & NET80211_SCAN_SS_MATCHED) {
            const struct wifi_nvs *nvs = g_wifi_nvs;
            finish = !(nvs->sta_owe != 0 &&
                       (nvs->sta_minauth == WIFI_AUTH_OPEN ||
                        nvs->sta_minauth == WIFI_AUTH_OWE));
        }

        owe = (struct wifi_owe_transition_data *)(void *)sta_get_owe_data();
        if (owe != NULL) {
            if (((g_ic.scan_flags & NET80211_IC_SCAN_F_OWE_CHANNEL_VISITED) &&
                 check_bss_queue(owe->owe_bssid) &&
                 cnx_rc_search(owe->open_bssid) != NULL) ||
                (g_ic.owe_transition_state == 0 &&
                 (g_scan->ss_state & NET80211_SCAN_SS_MATCHED))) {
                g_ic.scan_flags = 0;
                finish = 1;
            }
        }

        if (finish) {
            wifi_log(1, 8, 4, "find first mathched ssid, scan done");
            scan_done(0, 0);
            return;
        }
    }

    scan = g_scan;
    if (status != 0) {
        g_osi_funcs_p->_timer_disarm(scan->inter_chan_timer);
        scan = g_scan;
        scan->ss_state = (uint8_t)(scan->ss_state & ~NET80211_SCAN_SS_MATCHED);
        wifi_log(1, 8, 4, "stop scan timer and scan, ss_state=0x%x", (unsigned)scan->ss_state);
        scan_done(0, 1);
        return;
    }

    type = scan_load_u32(&scan->type);
    if (!(type & (NET80211_SCAN_T_CHAN_BITMAP | 0x100u))) {
        if (!(type & 0x200u))
            g_osi_funcs_p->_timer_disarm(scan->inter_chan_timer);
        wifi_log(1, 8, 5, "hint scan, stop scan");
        scan_done(0, 0);
        return;
    }

    g_osi_funcs_p->_timer_disarm(scan->inter_chan_timer);
    s_current_scan_duration += s_current_channel_duration;
    return_home = pm_is_force_return_home_chan() ||
                  s_current_scan_duration >= s_max_scan_duration;

    if (scan_load_u32(&g_ic.ap_vif) == 0) {
        if (g_osi_funcs_p->_coex_status_get() &&
            !pm_is_force_return_home_chan() && g_scan->coex_background_scan == 0)
            goto next_channel;

        if (sta == NULL || scan_load_u32(&sta->bss) == 0)
            goto next_channel;
    }

    scan = g_scan;
    type = scan_load_u32(&scan->type);
    /* Dwell limit of this channel: passive or maximum active time. */
    if (scan_load_u32((const uint8_t *)scan +
                      ((type & NET80211_SCAN_T_PASSIVE)
                           ? offsetof(struct net80211_scan, passive)
                           : offsetof(struct net80211_scan, active_max))) <= 30u ||
        !return_home)
        goto next_channel;

    home_delay = scan->home_chan_dwell_time;
    if (g_osi_funcs_p->_coex_status_get() && pm_open) {
        uint64_t now = (uint64_t)g_osi_funcs_p->_esp_timer_get_time();
        uint32_t lo = (uint32_t)now;
        uint32_t hi = (uint32_t)(now >> 32);

        if (pm_is_force_return_home_chan()) {
            pm_coex_customized_wifi_time_slice(lo, hi, 50000u, 0);
            home_delay = 50;
        } else if (g_scan->coex_background_scan != 0 || scan_load_u32(&g_ic.ap_vif) != 0) {
            pm_coex_update_wifi_time_slice_state(lo, hi, 1);
        }
    }

    s_current_scan_duration = 0;
    chm_return_home_channel();
    wifi_log(1, 8, 5, "start scan timer");
    pm_on_channel();
    g_osi_funcs_p->_timer_arm(g_scan->oper_chan_timer, home_delay, 0);
    scan_flush_all_tx_buf(1);
    return;

next_channel:
    sta_reset_beacon_timeout();
    scan_next_channel();
}
