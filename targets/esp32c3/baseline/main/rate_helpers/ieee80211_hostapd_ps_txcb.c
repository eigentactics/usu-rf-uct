/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"

extern struct net80211_node *cnx_node_search(const uint8_t *);
extern void ieee80211_pwrsave_txcb(struct net80211_node *,
                                   struct net80211_ebuf *);

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

void ieee80211_hostapd_ps_txcb(struct net80211_ebuf *eb)
{
    if (g_ic.ap_vif == 0 || eb == 0)
        return;

    const uint8_t *eb_bytes = (const uint8_t *)eb;
    const uint8_t *buffer = (const uint8_t *)(uintptr_t)load_le32(
        eb_bytes + offsetof(struct net80211_ebuf, desc));
    const uint8_t *frame = (const uint8_t *)(uintptr_t)load_le32(
        buffer + offsetof(struct net80211_lldesc, buf));
    const uint8_t *metadata = (const uint8_t *)(uintptr_t)load_le32(
        eb_bytes + offsetof(struct net80211_ebuf, txdesc));
    uint32_t flags = load_le32(metadata);

    struct net80211_node *node = cnx_node_search(
        frame + ((flags & 0x00040000u)
                     ? 12u /* descriptor prefix shifts the peer address */
                     : offsetof(struct net80211_frame, addr1)));
    if (node != 0)
        ieee80211_pwrsave_txcb(node, eb);
}
