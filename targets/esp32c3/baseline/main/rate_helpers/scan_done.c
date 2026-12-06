/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"
#include "net80211/wifi_defs.h"

extern void *g_wifi_global_lock;
extern uint8_t connect_scan_flag;
extern uint16_t scannum;

extern int pm_offchan_is_waiting(void);
extern void pm_offchan_execute_ready_cb(uint32_t);
extern void chm_return_home_channel(void);
extern void scan_flush_all_tx_buf(uint32_t);
extern void chm_release_lock(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_set_rx_policy(uint32_t);
extern int scan_build_chan_list(uint32_t, uint8_t);
extern void scan_set_global_scan_times(void);
extern void scan_reset_offchan_duration(void);
extern void pm_on_channel(void);
extern void wifi_gpio_debug(uint32_t, uint32_t);
extern void clear_bss_queue(void);
extern void wifi_scan_restore_random_mac(void);
extern void wifi_event_post(uint32_t, const void *, uint32_t);

void scan_done(uint32_t reason, uint32_t status)
{
    void (*callback)(uint32_t, uint32_t) = g_scan->done_cb;

    if (g_ic.sta_vif == NULL) {
        wifi_log(1, 8, 4, "sta is null");
        return;
    }

    if (pm_offchan_is_waiting())
        pm_offchan_execute_ready_cb(4);
    chm_return_home_channel();
    scan_flush_all_tx_buf(1);
    chm_release_lock();

    struct net80211_scan *scan = g_scan;
    uint8_t state = scan->ss_state;
    scan->just_scan = 0;
    scan->type = 0;
    scan->ss_state = (uint8_t)(state & ~(NET80211_SCAN_SS_RUNNING | NET80211_SCAN_SS_MATCHED));
    scan->priority = 2;
    g_ic.owe_transition_state = 0;
    scan->show_hidden = 0;
    scan->max_scan_ap_num = 0;
    scan->coex_background_scan = 0;

    g_osi_funcs_p->_timer_disarm(scan->inter_chan_timer);
    g_osi_funcs_p->_timer_disarm(g_scan->oper_chan_timer);
    g_scan->done_cb = NULL;

    wifi_log(1, 12, 4, "filter: set rx policy=%d", 4u);
    wifi_set_rx_policy(4);
    scan_build_chan_list(256, 20);
    scan_set_global_scan_times();

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    scan = g_scan;
    scan->scan_id |= 128u;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);

    scan_reset_offchan_duration();

    uint32_t now = *(volatile uint32_t *)(uintptr_t)0x60035000u;
    scan = g_scan;
    wifi_log(1, 8, 5,
             "scan_done: arg=%p, status=%d, cur_time=%d, scan_id=%d, scan state=%x",
             (unsigned)reason, (unsigned)status, (unsigned)now,
             (unsigned)scan->scan_id, (unsigned)scan->ss_state);

    if (g_ic.mesh_enabled == 0)
        pm_on_channel();
    wifi_gpio_debug(15, 1);

    if (callback != NULL) {
        void *arg = g_scan->done_arg;

        /*
         * A scan started for the IC scan result queue passes &g_ic.scan_ap_list;
         * the callback then receives the queue head instead.
         */
        if (arg == (void *)&g_ic.scan_ap_list) {
            wifi_log(1, 8, 5, "call scan_done cb, arg=%p", arg);
            arg = *(void **)g_scan->done_arg;
        } else {
            wifi_log(1, 8, 5, "call scan_done cb, arg=%p", arg);
            arg = g_scan->done_arg;
        }

        callback((uint32_t)(uintptr_t)arg, status);
        clear_bss_queue();
        if (connect_scan_flag == 1 && status == 0)
            connect_scan_flag = 0;
    } else {
        /* wifi_event_sta_scan_done_t */
        struct {
            uint32_t status;
            uint8_t number;
            uint8_t scan_id;
        } event;

        wifi_scan_restore_random_mac();
        wifi_log(1, 8, 4, "Send scan done event: status=%d, apnum=%d",
                 (unsigned)status, (unsigned)scannum);

        event.number = (uint8_t)scannum;
        event.status = status;
        event.scan_id = (uint8_t)g_scan->scan_id;
        /* The original leaves the two trailing padding bytes unspecified. */
        wifi_event_post(NET80211_WIFI_EVENT_SCAN_DONE, &event, sizeof event);
    }
}
