/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "net80211/scan.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void scan_next_channel(void);

void scan_inter_channel_timeout_process(uint32_t arg)
{
    struct net80211_scan *scan = g_scan;

    wifi_log(1u, 8u, 5u, "inter_channel_timeout: arg=%p, ss_state=0x%x",
             (unsigned)arg, (unsigned)scan->ss_state);

    scan = g_scan;
    uint8_t state = scan->ss_state;

    if ((state & NET80211_SCAN_SS_RUNNING) == 0)
        return;

    if ((state & (NET80211_SCAN_SS_ON_CHANNEL | NET80211_SCAN_SS_CHAN_PENDING)) != 0) {
        wifi_log(1u, 8u, 5u, "channel used");
        g_osi_funcs_p->_timer_arm(g_scan->inter_chan_timer, 0u, 0u);
        return;
    }

    if ((scan->type & 0x200u) != 0)
        g_osi_funcs_p->_timer_arm(scan->inter_chan_timer, scan->reserved_02c, 0u);

    scan_next_channel();
}
