/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ht.h"

/* Keep the unsized byte view used by the retail-like -Os schedule. */
extern uint8_t ieee80211_ht_node_init_ic_bytes[] __asm__("g_ic");
extern void ieee80211_ht_node_cleanup(uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))
#define VAP_ADDR(vap, member) \
    ((vap) + offsetof(struct net80211_vap, member))

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u32(uint8_t *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

void ieee80211_ht_node_init(uint8_t *node)
{
    uint8_t *vap;
    uint32_t flags;
    uint32_t vap_flags;

    if (node == NULL) {
        wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_ht.c", 1982);
        for (;;) {
        }
    }

    flags = load_u32(NODE_ADDR(node, flags));
    memcpy(&vap, NODE_ADDR(node, vap), sizeof vap);

    if (flags & NET80211_NODE_F_HT)
        ieee80211_ht_node_cleanup(node);

    flags = load_u32(NODE_ADDR(node, flags));
    store_u32(NODE_ADDR(node, flags), flags | NET80211_NODE_F_HT);

    vap_flags = load_u32(VAP_ADDR(vap, flags_ht));
    if ((vap_flags & IEEE80211_FHT_AMPDU_TX) &&
        (load_u32(VAP_ADDR(vap, iface)) != NET80211_IFACE_STA ||
         ieee80211_ht_node_init_ic_bytes[
             NET80211_IC_OFFSET(sta_security.pairwise_cipher)] !=
             NET80211_CIPHER_TKIP))
        store_u32(NODE_ADDR(node, flags),
                  flags | NET80211_NODE_F_HT | IEEE80211_NODE_AMPDU);

    if (vap_flags & IEEE80211_FHT_AMSDU_TX)
        store_u32(NODE_ADDR(node, flags),
                  load_u32(NODE_ADDR(node, flags)) |
                      IEEE80211_NODE_AMSDU_TX);
}

#undef VAP_ADDR
#undef NODE_ADDR
