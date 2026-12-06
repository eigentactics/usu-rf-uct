/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/node.h"
#include "net80211/wifi_defs.h"

#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))

int ieee80211_phy_type_get(const uint8_t *info)
{
    const uint8_t type = *NODE_ADDR(info, phy_mode);

    if (type == NET80211_PHY_LR)
        return 6;
    if (type != NET80211_PHY_11BGN)
        return type != NET80211_PHY_11B;

    const uint8_t mode = NODE_ADDR(info, chan)[1];

    /* Bits 15 and 16 of the little-endian node flags word. */
    const unsigned bit15 = (NODE_ADDR(info, flags)[1] >> 7) & 1u;
    const unsigned bit16 = NODE_ADDR(info, flags)[2] & 1u;

    if (mode == WIFI_SECOND_CHAN_ABOVE || mode == WIFI_SECOND_CHAN_BELOW) {
        const int first = (mode == WIFI_SECOND_CHAN_ABOVE) ? 1 : 5;
        const uint8_t index = (uint8_t)(NODE_ADDR(info, chan)[0] - first);

        if (index <= 8)
            return 4 + (int)bit16;
    }

    return 2 + (int)bit15;
}

#undef NODE_ADDR
