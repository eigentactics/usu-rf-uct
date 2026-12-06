/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"

extern void ampdu_dispatch_upto(struct net80211_node *,
                                struct ieee80211_rx_ampdu *, uint16_t);

void ieee80211_process_bar_info(struct net80211_node *ni,
                                uint16_t bar_control, uint16_t bar_sequence)
{
    const unsigned tid = bar_control >> 12;
    if (tid > 7u)
        return;

    struct ieee80211_rx_ampdu *rap = ni->rx_ampdu[tid];
    if (rap == NULL)
        return;

    if ((rap->rxa_flags & IEEE80211_AGGR_RUNNING) == 0)
        return;

    const uint16_t current = rap->rxa_start;
    const uint16_t sequence = bar_sequence >> 4;
    if (current == sequence)
        return;

    const uint32_t delta = 4096u + (uint32_t)sequence - (uint32_t)current;
    if ((delta & 0x800u) != 0)
        return;

    ampdu_dispatch_upto(ni, rap, sequence);
}
