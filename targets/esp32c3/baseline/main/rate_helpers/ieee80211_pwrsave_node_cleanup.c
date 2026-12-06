/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern void pwrsave_flushq(struct net80211_node *, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load_word(const uint8_t *addr)
{
    return *(const volatile alias_u32 *)addr;
}

static inline void store_word(uint8_t *addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

void ieee80211_pwrsave_node_cleanup(struct net80211_node *node)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *state = (uint8_t *)(uintptr_t)load_word(
        (const uint8_t *)&g_ic + offsetof(struct ieee80211com, ap_vif));
    struct net80211_node *bss = (struct net80211_node *)(uintptr_t)load_word(
        state + offsetof(struct net80211_vap, nodes));
    uint8_t *bss_bytes = (uint8_t *)bss;

    pwrsave_flushq(node, 1);

    if ((load_word(node_bytes + offsetof(struct net80211_node, flags)) &
         NET80211_NODE_F_PWR_MGT) == 0)
        return;

    uint32_t count = load_word(state +
                               offsetof(struct net80211_vap, ps_sta_count)) -
                     UINT32_C(1);
    store_word(state + offsetof(struct net80211_vap, ps_sta_count), count);

    if (count == 0) {
        store_word(bss_bytes + offsetof(struct net80211_node, flags),
                   load_word(bss_bytes +
                             offsetof(struct net80211_node, flags)) &
                       ~NET80211_NODE_F_PWR_MGT);
        pwrsave_flushq(bss, 0);
    }
}
