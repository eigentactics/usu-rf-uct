/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern uint8_t g_hmac_cnt[];
extern struct net80211_ebuf *ieee80211_psq_take_head(struct net80211_psq *);
extern void ic_ebuf_recycle_tx(struct net80211_ebuf *);
extern int ieee80211_set_tim(struct net80211_node *, int);

typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef uint16_t u16_alias __attribute__((__may_alias__));

void ieee80211_psq_drop_one_pkt(struct net80211_node *node)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *ctx = (uint8_t *)(uintptr_t)
        *(const volatile u32_alias *)((const uint8_t *)&g_ic +
                                     offsetof(struct ieee80211com, ap_vif));

    struct net80211_ebuf *pkt = ieee80211_psq_take_head(&node->psq_state);
    if (!pkt)
        return;

    ic_ebuf_recycle_tx(pkt);

    volatile u32_alias *node_drops = (volatile u32_alias *)(node_bytes +
        offsetof(struct net80211_node, psq_state) +
        offsetof(struct net80211_psq, dropped));
    *node_drops = *node_drops + 1u;

    volatile u32_alias *ctx_drops = (volatile u32_alias *)(ctx +
        offsetof(struct net80211_vap, ps_dropped));
    *ctx_drops = *ctx_drops + 1u;

    uint32_t first = *(const volatile u32_alias *)(node_bytes +
        offsetof(struct net80211_node, psq_state) +
        offsetof(struct net80211_psq, depth));
    uint32_t second = *(const volatile u32_alias *)(node_bytes +
        offsetof(struct net80211_node, psq_state) +
        offsetof(struct net80211_psq, tx_pending));
    if ((uint32_t)(first + second) == 0)
        (void)ieee80211_set_tim(node, 0);

    volatile u16_alias *drops = (volatile u16_alias *)(g_hmac_cnt + 52);
    *drops = (uint16_t)(*drops + 1u);
}
