/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/node.h"
#include "net80211/vap.h"

extern void wifi_log(int, uint32_t, int, const char *, ...);
extern int ieee80211_is_lr_only(const struct net80211_node *);

/*
 * Derive the peer's phy mode from its negotiated rates (or take 11b/g/n
 * when ht is set), then cap it at the interface protocol.
 */
void ieee80211_setup_phy_mode(struct net80211_node *node, uint32_t ht)
{
    const struct net80211_vap *vap = NULL;

    if (node != NULL)
        vap = node->vap;

    if (vap == NULL) {
        wifi_log(1, UINT32_C(0x800), 1, "%s %d\n",
                 "ieee80211_input.c", 307);
        for (;;) {
        }
    }

    volatile struct net80211_node *out = node;

    if (ieee80211_is_lr_only(node) != 0) {
        out->phy_mode = NET80211_PHY_LR;
        return;
    }

    uint8_t configured_mode = vap->phymode;
    uint8_t phy_mode = NET80211_PHY_11BGN;

    if (ht == 0) {
        unsigned int rate_count = node->rate_count;

        if (rate_count > 4) {
            phy_mode = NET80211_PHY_11BG;
        } else {
            phy_mode = NET80211_PHY_11B;
            for (unsigned int i = 0; i < rate_count; ++i) {
                unsigned int rate = node->rates[i] & 0x7fu;

                /* 11b codes in 500 kb/s units: 1, 2, 5.5 and 11 Mb/s. */
                if (rate != 2 && rate != 4 && rate != 11 && rate != 22) {
                    phy_mode = NET80211_PHY_11BG;
                    break;
                }
            }
        }
    }

    out->peer_phy_mode = phy_mode;
    out->phy_mode = configured_mode < phy_mode ? configured_mode : phy_mode;
    if (configured_mode == NET80211_PHY_LR)
        out->phy_mode = NET80211_PHY_LR;
}
