/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void chm_cancel_op(void);
extern void scan_set_global_scan_times(void);
extern void scan_reset_offchan_duration(void);

static struct net80211_scan *load_scan(void)
{
    return *(struct net80211_scan *volatile *)&g_scan;
}

int scan_cancel(void)
{
    struct net80211_scan *scan = load_scan();
    void *gate;

    if (scan->ss_state & NET80211_SCAN_SS_RUNNING) {
        const uint16_t zero = 0;

        wifi_log(1u, 8u, 4u, "cancel previous scan, ss_state=0x%x, just_scan=%d",
                 (unsigned)scan->ss_state, (int)scan->just_scan);
        /* One halfword store clears ss_state and just_scan. */
        memcpy(&load_scan()->ss_state, &zero, sizeof zero);
        chm_cancel_op();

        g_osi_funcs_p->_timer_disarm(load_scan()->oper_chan_timer);
        g_osi_funcs_p->_timer_disarm(load_scan()->inter_chan_timer);
        scan_set_global_scan_times();

        scan = load_scan();
        g_ic.owe_transition_state = 0;
        scan->show_hidden = 0;
        scan->max_scan_ap_num = 0;
        scan->coex_background_scan = 0;
        scan_reset_offchan_duration();

        if (g_ic.mesh_enabled == 0)
            return 0;

        gate = (void *)scan->done_cb;
    } else {
        gate = (void *)(uintptr_t)g_ic.mesh_enabled;
    }

    if (gate == 0)
        return 0;

    return load_scan()->done_cb == 0 ? -1 : 0;
}
