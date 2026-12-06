/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"

extern void ampdu_tx_stop(struct net80211_node *, uint8_t);
extern void ampdu_rx_stop(struct net80211_node *, uint8_t);

/* Stop every block-ack session of the node and forget its HT capabilities. */
void ieee80211_ht_node_cleanup(struct net80211_node *ni)
{
    if (ni == 0)
        return;

    for (uint8_t tid = 0; tid < IEEE80211_BA_NUM_TID; ++tid) {
        ampdu_tx_stop(ni, tid);
        ampdu_rx_stop(ni, tid);
    }

    volatile uint32_t *flags = &ni->flags;
    uint32_t old_flags = *flags;

    *(volatile uint16_t *)&ni->htcap = 0;
    *flags = old_flags & ~NET80211_NODE_F_HT;
}
