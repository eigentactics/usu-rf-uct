/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern int ieee80211_psq_is_buff_pkt(struct net80211_psq *);
extern int ieee80211_set_tim(struct net80211_node *, int);
extern void ic_ebuf_recycle_tx(struct net80211_ebuf *);

/* The pinned target uses aligned 32-bit fields and 32-bit pointers. */
typedef uint32_t ps_word __attribute__((__may_alias__));

static inline uint32_t ps_load(const uint8_t *p)
{
    return *(const volatile ps_word *)p;
}

static inline void ps_store(uint8_t *p, uint32_t value)
{
    *(volatile ps_word *)p = value;
}

int ieee80211_pwrsave(struct net80211_node *node, struct net80211_ebuf *pkt)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *pkt_bytes = (uint8_t *)pkt;
    uint8_t *ic_state = (uint8_t *)(uintptr_t)ps_load(
        (const uint8_t *)&g_ic + offsetof(struct ieee80211com, ap_vif));
    uint8_t *queue = node_bytes + offsetof(struct net80211_node, psq_state);

    if (ieee80211_psq_is_buff_pkt(&node->psq_state) == 0) {
        ps_store(queue + offsetof(struct net80211_psq, dropped),
                 ps_load(queue + offsetof(struct net80211_psq, dropped)) + 1u);
        ps_store(ic_state + offsetof(struct net80211_vap, ps_dropped),
                 ps_load(ic_state + offsetof(struct net80211_vap, ps_dropped)) +
                     1u);
        ic_ebuf_recycle_tx(pkt);
        return 1;
    }

    uint32_t tail = ps_load(queue + offsetof(struct net80211_psq, tail));
    uint32_t pkt_addr = (uint32_t)(uintptr_t)pkt;

    if (tail == 0)
        ps_store(queue + offsetof(struct net80211_psq, head), pkt_addr);
    else
        ps_store((uint8_t *)(uintptr_t)tail +
                     offsetof(struct net80211_ebuf, next),
                 pkt_addr);

    uint32_t count = ps_load(queue + offsetof(struct net80211_psq, queued));
    ps_store(pkt_bytes + offsetof(struct net80211_ebuf, next), 0);
    ps_store(queue + offsetof(struct net80211_psq, tail), pkt_addr);
    ps_store(queue + offsetof(struct net80211_psq, queued), count + 1u);

    uint32_t depth = ps_load(queue + offsetof(struct net80211_psq, depth)) + 1u;
    ps_store(queue + offsetof(struct net80211_psq, depth), depth);
    ps_store(ic_state + offsetof(struct net80211_vap, ps_queued),
             ps_load(ic_state + offsetof(struct net80211_vap, ps_queued)) + 1u);

    if (depth == 1u)
        (void)ieee80211_set_tim(node, 1);

    return 0;
}
