/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ic_ebuf_recycle_rx(void *);
extern void ic_del_rx_ba(uint8_t);
extern void ampdu_free_rx_ba_index(uint8_t);

void ampdu_rx_stop(struct net80211_node *ni, uint8_t tid)
{
    struct ieee80211_rx_ampdu **entry = &ni->rx_ampdu[tid];
    struct ieee80211_rx_ampdu *rap = *entry;

    if (tid > 7u) {
        wifi_log(1u, 1024u, 2u, "invalid tid=%d", (unsigned)tid);
        return;
    }
    if (rap == NULL)
        return;

    for (uint32_t i = 0; i < rap->rxa_wnd; ++i) {
        struct net80211_ebuf **slot = &rap->rxa_eb[i];
        struct net80211_ebuf *buf = *slot;

        if (buf != NULL) {
            uint16_t len = buf->len;
            *slot = NULL;
            rap->rxa_qbytes -= len;
            ic_ebuf_recycle_rx(buf);

            uint16_t remaining = (uint16_t)(rap->rxa_qframes - 1u);
            rap->rxa_qframes = (int16_t)remaining;
            if (remaining == 0)
                break;
        }
    }

    uint32_t flags = rap->rxa_flags;
    uint8_t ba_index = (uint8_t)rap->rxa_ba_index;
    rap->rxa_flags = flags & ~(uint32_t)(IEEE80211_AGGR_XCHGPEND |
                                         IEEE80211_AGGR_RUNNING |
                                         IEEE80211_AGGR_WAITRX);
    ic_del_rx_ba(ba_index);
    ampdu_free_rx_ba_index((uint8_t)rap->rxa_ba_index);

    if (rap->rxa_eb != NULL)
        g_osi_funcs_p->_free(rap->rxa_eb);
    g_osi_funcs_p->_free(rap);

    *entry = NULL;
    ni->rx_ampdu_active = (uint16_t)(ni->rx_ampdu_active & ~(1u << tid));
}
