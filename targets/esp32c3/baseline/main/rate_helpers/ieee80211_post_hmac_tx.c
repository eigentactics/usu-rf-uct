/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/wifi_defs.h"

extern uint32_t s_tx_cacheq[2];
extern void ieee80211_recycle_cache_eb(void *);
extern int pp_post(uint32_t, uint32_t);

int ieee80211_post_hmac_tx(struct net80211_ebuf *eb)
{
    if (g_ic.hmac_stopped != 0) {
        ieee80211_recycle_cache_eb(eb);
        return ESP_ERR_WIFI_NOT_STARTED;
    }

    uint32_t tail = s_tx_cacheq[1];
    struct net80211_ebuf **link = &eb->next;
    struct net80211_ebuf *zero = 0;
    uint32_t entry = (uint32_t)(uintptr_t)eb;

    *link = zero;
    *(uint32_t *)(uintptr_t)tail = entry;
    s_tx_cacheq[1] = (uint32_t)(uintptr_t)link;

    return pp_post(5, 0) == 0 ? 0 : ESP_ERR_WIFI_POST;
}
