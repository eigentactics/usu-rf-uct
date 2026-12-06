/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "pp/esf_buf.h"

extern int config_is_cache_tx_buf_enabled(void);
extern void *ic_ebuf_alloc(uint32_t, uint32_t, uint32_t);
extern void *s_netstack_ref;

void *ieee80211_alloc_tx_buf(uint32_t size, uint32_t arg, void *netstack_buf)
{
    if (!config_is_cache_tx_buf_enabled())
        return ic_ebuf_alloc(size, ESF_BUF_TYPE_TX, arg);

    struct net80211_ebuf *buf =
        ic_ebuf_alloc(netstack_buf ? 0 : size, ESF_BUF_TYPE_TX_CACHE, arg);
    if (buf == NULL)
        return NULL;

    if (netstack_buf == NULL) {
        buf->netstack_buf = NULL;
    } else {
        struct net80211_lldesc *desc = buf->desc;
        buf->netstack_buf = netstack_buf;
        desc->buf = (uint8_t *)(uintptr_t)size;

        void (*ref)(void *) = (void (*)(void *))s_netstack_ref;
        if (ref != NULL)
            ref(netstack_buf);
    }

    return buf;
}
