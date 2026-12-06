/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

typedef uint32_t psq_word __attribute__((__may_alias__));

static inline uint32_t psq_load(const uint8_t *base, unsigned offset)
{
    return *(const volatile psq_word *)(base + offset);
}

static inline void psq_store(uint8_t *base, unsigned offset, uint32_t value)
{
    *(volatile psq_word *)(base + offset) = value;
}

struct net80211_ebuf *ieee80211_psq_take_tail(struct net80211_psq *queue)
{
    uint8_t *queue_bytes = (uint8_t *)queue;
    uint8_t *ic_state = (uint8_t *)(uintptr_t)psq_load(
        (const uint8_t *)&g_ic, offsetof(struct ieee80211com, ap_vif));
    uint32_t tail = psq_load(
        queue_bytes, offsetof(struct net80211_psq, tail));
    uint32_t cursor = psq_load(
        queue_bytes, offsetof(struct net80211_psq, head));

    if (cursor == tail) {
        psq_store(queue_bytes, offsetof(struct net80211_psq, tail), 0);
        psq_store(queue_bytes, offsetof(struct net80211_psq, head), 0);
    } else {
        uint32_t prev;
        do {
            prev = cursor;
            cursor = psq_load((const uint8_t *)(uintptr_t)prev,
                              offsetof(struct net80211_ebuf, next));
        } while (cursor != tail);

        psq_store(queue_bytes, offsetof(struct net80211_psq, tail), prev);
        psq_store((uint8_t *)(uintptr_t)prev,
                  offsetof(struct net80211_ebuf, next), 0);
    }

    if (tail != 0) {
        psq_store(queue_bytes, offsetof(struct net80211_psq, queued),
                  psq_load(queue_bytes,
                           offsetof(struct net80211_psq, queued)) - 1u);
        psq_store(queue_bytes, offsetof(struct net80211_psq, depth),
                  psq_load(queue_bytes,
                           offsetof(struct net80211_psq, depth)) - 1u);
        psq_store(ic_state, offsetof(struct net80211_vap, ps_queued),
                  psq_load(ic_state,
                           offsetof(struct net80211_vap, ps_queued)) - 1u);
    }

    return (struct net80211_ebuf *)(uintptr_t)tail;
}
