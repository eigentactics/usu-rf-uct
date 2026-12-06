/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern int ieee80211_set_tim(struct net80211_node *, int);
extern void pwrsave_flushq(struct net80211_node *, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline volatile alias_u32 *word_at(uint8_t *base, unsigned offset)
{
    return (volatile alias_u32 *)(base + offset);
}

void ieee80211_node_pwrsave(struct net80211_node *node, int enable)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *ic = (uint8_t *)(uintptr_t)*word_at(
        (uint8_t *)&g_ic, offsetof(struct ieee80211com, ap_vif));
    uint32_t flags = *word_at(node_bytes,
                              offsetof(struct net80211_node, flags));
    struct net80211_node *bss = (struct net80211_node *)(uintptr_t)*word_at(
        ic, offsetof(struct net80211_vap, nodes));
    uint8_t *bss_bytes = (uint8_t *)bss;
    uint32_t count = *word_at(ic, offsetof(struct net80211_vap, ps_sta_count));
    const uint32_t ps_bit = NET80211_NODE_F_PWR_MGT;

    if (enable != 0) {
        *word_at(node_bytes, offsetof(struct net80211_node, flags)) =
            flags | ps_bit;
        count += UINT32_C(1);
        *word_at(ic, offsetof(struct net80211_vap, ps_sta_count)) = count;

        if (count != 0 && count <= INT32_MAX)
            *word_at(bss_bytes, offsetof(struct net80211_node, flags)) =
                *word_at(bss_bytes, offsetof(struct net80211_node, flags)) |
                ps_bit;
        return;
    }

    *word_at(node_bytes, offsetof(struct net80211_node, flags)) =
        flags & ~ps_bit;
    count -= UINT32_C(1);
    *word_at(ic, offsetof(struct net80211_vap, ps_sta_count)) = count;

    if (count == 0) {
        *word_at(bss_bytes, offsetof(struct net80211_node, flags)) =
            *word_at(bss_bytes, offsetof(struct net80211_node, flags)) &
            ~ps_bit;
        pwrsave_flushq(bss, 0);
    }

    (void)ieee80211_set_tim(node, 0);
    if (*word_at(node_bytes, offsetof(struct net80211_node, psq_state) +
                              offsetof(struct net80211_psq, depth)) != 0)
        pwrsave_flushq(node, 0);
}
