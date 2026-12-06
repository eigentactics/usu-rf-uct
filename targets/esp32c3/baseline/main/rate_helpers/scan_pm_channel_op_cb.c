/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "net80211/scan.h"

void scan_pm_channel_op_cb(void)
{
    struct net80211_scan *scan = g_scan;

    if ((scan->ss_state & NET80211_SCAN_SS_RUNNING) == 0)
        return;

    g_osi_funcs_p->_timer_disarm(scan->inter_chan_timer);
    g_osi_funcs_p->_timer_arm(g_scan->inter_chan_timer, 0, 0);
}
