/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/timer.h"

extern int ieee80211_send_beacon(struct net80211_timer_msg *);
extern int ieee80211_hostap_handle(struct net80211_timer_msg *);

void ieee80211_register_hostap_timer(void)
{
    for (struct net80211_timer_info *entry = g_timer_info;
         entry != g_timer_info + NET80211_TIMER_INFO_COUNT;
         ++entry) {
        net80211_timer_handler_t handler;

        switch (entry->id) {
        case NET80211_TIMER_SEND_BEACON:
            handler = ieee80211_send_beacon;
            break;
        case NET80211_TIMER_HOSTAP_HANDLE:
            handler = ieee80211_hostap_handle;
            break;
        default:
            continue;
        }

        entry->handler = handler;
    }
}
