/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern struct net80211_node *ieee80211_psq_find_max_bss(void);
extern void ieee80211_psq_drop_one_pkt(struct net80211_node *);
extern void ieee80211_psq_send_one_pkt(struct net80211_node *);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef int32_t alias_i32 __attribute__((__may_alias__));

static inline uint8_t *load_ptr(const uint8_t *addr)
{
    return (uint8_t *)(uintptr_t)*(const volatile alias_u32 *)addr;
}

static inline int32_t load_i32(const uint8_t *addr)
{
    return *(const volatile alias_i32 *)addr;
}

int ieee80211_psq_is_buff_pkt(void)
{
    uint8_t *state = load_ptr((const uint8_t *)&g_ic +
                              offsetof(struct ieee80211com, ap_vif));
    int32_t count = load_i32(state + offsetof(struct net80211_vap, ps_queued));
    int32_t limit = load_i32(state +
                             offsetof(struct net80211_vap, ps_queue_limit));

    if (count < limit)
        return 1;

    struct net80211_node *current = (struct net80211_node *)load_ptr(
        state + offsetof(struct net80211_vap, nodes));
    struct net80211_node *max_bss = ieee80211_psq_find_max_bss();

    if (max_bss != 0) {
        int32_t max_count = load_i32((const uint8_t *)max_bss +
            offsetof(struct net80211_node, psq_state) +
            offsetof(struct net80211_psq, depth));
        int32_t current_count = load_i32((const uint8_t *)current +
            offsetof(struct net80211_node, psq_state) +
            offsetof(struct net80211_psq, depth));

        if (current_count < max_count) {
            ieee80211_psq_drop_one_pkt(max_bss);
            return 1;
        }
    }

    ieee80211_psq_send_one_pkt(current);
    return 1;
}
