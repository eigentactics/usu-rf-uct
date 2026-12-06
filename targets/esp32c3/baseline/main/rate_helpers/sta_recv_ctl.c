/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/node.h"

extern void ieee80211_recv_bar(struct net80211_node *, struct net80211_ebuf *);

void sta_recv_ctl(struct net80211_node *arg0, struct net80211_ebuf *arg1,
                  uint32_t arg2)
{
    if (arg2 == IEEE80211_FC0_SUBTYPE_BAR)
        ieee80211_recv_bar(arg0, arg1);
}
