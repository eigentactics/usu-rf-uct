/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

/* Node flag set while A-MSDU may be used with this peer. */
#define NET80211_NODE_F_AMSDU UINT32_C(0x00080000)

/*
 * arg1/arg2 are the peer's SPP A-MSDU capable and required bits (RSN
 * capabilities bits 10 and 11); the local values come from
 * g_ic.spp_attr[] of the node's interface (esp_wifi_get_spp_attrubute_internal).
 * Every field is accessed through volatile loads and stores, as in the original.
 */
void ieee80211_amsdu_negotiate(struct net80211_node *node, uint8_t arg1, uint8_t arg2)
{
    const struct net80211_vap *owner = *(struct net80211_vap *const volatile *)&node->vap;
    uint32_t mode = *(const volatile uint32_t *)&owner->iface;
    uint16_t local = 0;

    if (mode == NET80211_IFACE_STA)
        local = *(const volatile uint16_t *)&g_ic.spp_attr[0];
    else if (mode == NET80211_IFACE_AP)
        local = *(const volatile uint16_t *)&g_ic.spp_attr[1];

    volatile uint32_t *flags = &node->flags;
    uint32_t cleared = *flags & ~NET80211_NODE_F_AMSDU;
    uint16_t peer = (uint16_t)(((uint32_t)arg1 << 10) |
                               ((uint32_t)arg2 << 11));
    uint8_t result = 0;
    int enable = 0;

    *flags = cleared;

    if (local == 0x0400u || local == 0x0c00u) {
        if (local == 0x0400u && peer == 0u) {
            enable = 1;
        } else if ((peer & 0xf7ffu) == 0x0400u) {
            enable = 1;
            result = 1;
        }
    } else if (local == 0u && (peer & 0xf800u) == 0u) {
        enable = 1;
    }

    if (enable)
        *flags = cleared | NET80211_NODE_F_AMSDU;

    *(volatile uint8_t *)&node->spp_amsdu = result;
}
