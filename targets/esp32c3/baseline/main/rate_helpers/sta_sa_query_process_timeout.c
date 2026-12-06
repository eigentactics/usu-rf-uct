/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ieee80211_sta_new_state(struct ieee80211com *, uint32_t, uint32_t);

void sta_sa_query_process_timeout(void)
{
    struct net80211_node *bss = net80211_sta_vap()->bss;

    if (bss == NULL) {
        wifi_log(1, 0x10004, 2, "BSS already removed, simply leave...");
        return;
    }

    g_osi_funcs_p->_timer_disarm(bss->sa_query_retry_timer);
    g_osi_funcs_p->_timer_done(bss->sa_query_retry_timer);

    wifi_log(1, 64, 3, "No response to %d SA Queries, reset connection sending disassoc",
             (int)bss->sa_query_count);

    bss->sa_query_count = 0;
    bss->sa_query_pending = 0;

    ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, 0xd100);
}
