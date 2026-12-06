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
extern int chm_is_at_home_channel(void);
extern void ic_tx_pkt(struct net80211_ebuf *);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline volatile alias_u16 *halfword_at(void *p)
{
    return (volatile alias_u16 *)p;
}

static inline volatile alias_u32 *word_at(void *p)
{
    return (volatile alias_u32 *)p;
}

void ieee80211_psq_send_one_pkt(struct net80211_node *node)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *stats = (uint8_t *)(uintptr_t)*word_at(
        (uint8_t *)&g_ic + offsetof(struct ieee80211com, ap_vif));
    struct net80211_ebuf *pkt = ieee80211_psq_take_head(&node->psq_state);

    if (pkt == 0)
        return;

    if (chm_is_at_home_channel() != 0) {
        ic_tx_pkt(pkt);
        ++*halfword_at(g_hmac_cnt + 50);
    } else {
        volatile alias_u32 *tail_slot = word_at(
            (uint8_t *)&g_ic + offsetof(struct ieee80211com, pending_tx_tail));
        volatile alias_u32 *old_tail =
            (volatile alias_u32 *)(uintptr_t)*tail_slot;

        *word_at((uint8_t *)pkt + offsetof(struct net80211_ebuf, next)) = 0;
        *old_tail = (uint32_t)(uintptr_t)pkt;
        *tail_slot = (uint32_t)(uintptr_t)((uint8_t *)pkt +
                                           offsetof(struct net80211_ebuf, next));
    }

    ++*word_at(node_bytes + offsetof(struct net80211_node, psq_state) +
               offsetof(struct net80211_psq, tx_pending));
    ++*word_at(stats + offsetof(struct net80211_vap, ps_tx));
}
