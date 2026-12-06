/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"

extern uint8_t connect_scan_flag;
extern uint8_t passive_scan_send_probereq[8];

extern int chm_acquire_lock(uint32_t, void *, uint32_t);
extern void wifi_gpio_debug(uint32_t, uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void scan_done(uint32_t, uint32_t);
extern void scan_start_handler(uint32_t, uint32_t);
extern int scan_pm_offchan(void (*)(uint32_t, uint32_t));

typedef uint32_t scan_word_t __attribute__((__may_alias__));

int scan_start(uint32_t type, uint8_t priority, uint32_t done_cb, uint32_t done_arg)
{
    struct net80211_vap *sta = net80211_sta_vap();

    if (sta->connect_status == 1 && (g_scan->ss_state & NET80211_SCAN_SS_RUNNING) != 0)
        connect_scan_flag = 1;

    g_osi_funcs_p->_timer_disarm(sta->mlme_timer);
    g_osi_funcs_p->_timer_done(net80211_sta_vap()->mlme_timer);

    *(volatile scan_word_t *)passive_scan_send_probereq = 0;
    *(volatile scan_word_t *)(passive_scan_send_probereq + 4) = 0;

    if (chm_acquire_lock(priority, (void *)scan_done, 0) == 3) {
        wifi_log(1, 8, 2, "scan: failed to lock the channel, priority=%d", (unsigned)priority);
        return -1;
    }

    wifi_gpio_debug(15, 0);

    volatile struct net80211_scan *scan = g_scan;
    scan->priority = priority;
    *(volatile uint32_t *)&scan->done_cb = done_cb;
    *(volatile uint32_t *)&scan->done_arg = done_arg;
    scan->type = type;
    scan->ss_state = NET80211_SCAN_SS_RUNNING;

    int result = scan_pm_offchan(scan_start_handler);
    if (result != 0) {
        wifi_log(1, 8, 2, "scan: completing via scan_done(FAIL) after pm refused off-channel");
        scan_done(0, 1);
    }
    return result;
}
