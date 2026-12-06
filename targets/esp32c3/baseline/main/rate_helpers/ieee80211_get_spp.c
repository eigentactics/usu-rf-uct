/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern struct net80211_node *cnx_node_search(const uint8_t *);

/* The original reads the BSS pointer a byte at a time. */
static uint32_t load_le32(const void *src)
{
    const uint8_t *p = src;
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

/* SPP A-MSDU capability of the peer node (selector 0: the STA's BSS). */
uint8_t ieee80211_get_spp(uint32_t selector, const uint8_t *addr)
{
    const struct net80211_node *node;
    if (selector != 0) {
        node = cnx_node_search(addr);
    } else {
        const struct net80211_vap *sta = net80211_sta_vap();
        if (sta == 0)
            return 0;
        uint32_t node_addr = load_le32(&sta->bss);
        if (node_addr == 0)
            return 0;
        node = (const struct net80211_node *)(uintptr_t)node_addr;
    }
    return node != 0 ? node->spp_amsdu : 0;
}
