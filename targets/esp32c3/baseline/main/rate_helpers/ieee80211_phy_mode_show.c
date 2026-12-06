/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/node.h"

#define NODE_BYTE(node, member) \
    ((node)[offsetof(struct net80211_node, member)])

void ieee80211_phy_mode_show(const uint8_t *phy, char *out)
{
    const char *mode;

    switch (NODE_BYTE(phy, phy_mode)) {
    case NET80211_PHY_11B:
        mode = NODE_BYTE(phy, phy_lr) ? "lrb" : "b";
        break;
    case NET80211_PHY_11BG:
        mode = NODE_BYTE(phy, phy_lr) ? "lrbg" : "bg";
        break;
    case NET80211_PHY_11BGN:
        mode = NODE_BYTE(phy, phy_lr) ? "lrbgn" : "bgn";
        break;
    case NET80211_PHY_LR:
        mode = "lr";
        break;
    default:
        return;
    }

    /* Keep the external call even when strcpy is a compiler builtin. */
    char *(*volatile copy)(char *, const char *) = strcpy;
    (void)copy(out, mode);
}

#undef NODE_BYTE
