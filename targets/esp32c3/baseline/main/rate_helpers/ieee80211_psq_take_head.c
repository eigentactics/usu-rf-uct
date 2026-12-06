/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

typedef uint32_t psq_word_t __attribute__((__may_alias__));

static inline volatile psq_word_t *psq_word(uint8_t *base, unsigned offset)
{
    return (volatile psq_word_t *)(base + offset);
}

struct net80211_ebuf *ieee80211_psq_take_head(struct net80211_psq *queue)
{
    uint8_t *queue_bytes = (uint8_t *)queue;
    uint32_t ic_addr = *psq_word(
        (uint8_t *)&g_ic, offsetof(struct ieee80211com, ap_vif));
    uint32_t head_addr = *psq_word(
        queue_bytes, offsetof(struct net80211_psq, head));
    uint32_t tail_addr = *psq_word(
        queue_bytes, offsetof(struct net80211_psq, tail));
    struct net80211_ebuf *head =
        (struct net80211_ebuf *)(uintptr_t)head_addr;

    if (tail_addr == head_addr) {
        *psq_word(queue_bytes, offsetof(struct net80211_psq, tail)) = 0;
        *psq_word(queue_bytes, offsetof(struct net80211_psq, head)) = 0;
        if (head_addr == 0)
            return head;
    } else {
        uint32_t next_addr = *psq_word(
            (uint8_t *)head, offsetof(struct net80211_ebuf, next));
        *psq_word(queue_bytes, offsetof(struct net80211_psq, head)) = next_addr;
        *psq_word((uint8_t *)head, offsetof(struct net80211_ebuf, next)) = 0;
    }

    *psq_word(queue_bytes, offsetof(struct net80211_psq, queued)) -= 1u;
    *psq_word(queue_bytes, offsetof(struct net80211_psq, depth)) -= 1u;
    *psq_word((uint8_t *)(uintptr_t)ic_addr,
              offsetof(struct net80211_vap, ps_queued)) -= 1u;

    return head;
}
