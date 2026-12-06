/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"

extern void (*s_netstack_free)(void *);
extern void ic_ebuf_recycle_tx(void *);

void ieee80211_recycle_cache_eb(struct net80211_ebuf *eb)
{
    void *netstack_buf = eb->netstack_buf;

    if (netstack_buf != NULL) {
        eb->desc->buf = eb->data + 36;

        void (*free_buf)(void *) = s_netstack_free;
        if (free_buf != 0)
            free_buf(netstack_buf);
    }

    ic_ebuf_recycle_tx(eb);
}
