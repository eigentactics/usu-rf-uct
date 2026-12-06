/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ht.h"

/* Compact the reorder slots after dispatching the first `index` of them. */
void ampdu_dispatch_movement(struct ieee80211_rx_ampdu *rap, uint8_t index)
{
    int remaining = rap->rxa_qframes;
    if (remaining == 0)
        return;

    uint16_t limit = rap->rxa_wnd;

    uint32_t dst = 1;
    for (uint32_t src = (uint32_t)index + 1; src < limit; ++src, ++dst) {
        struct net80211_ebuf **slots = rap->rxa_eb;
        struct net80211_ebuf *entry = slots[src];
        if (entry == NULL)
            continue;

        slots[dst] = entry;
        slots[src] = NULL;

        if (--remaining == 0)
            return;
    }
}
