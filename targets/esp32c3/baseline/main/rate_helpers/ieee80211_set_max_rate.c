/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/node.h"
#include "net80211/vap.h"

extern void wifi_log(int, uint32_t, int, const char *, ...);
extern void ic_set_sta(int, struct net80211_node *);

static const char rate_change_format[] =
    "set max rate: from <rate=%d, phy=%d, sig=%d> to "
    "<rate=%d, phy=%d sig=%d>";
static const char rate_candidates_format[] =
    "sig_b=%d, sig_g=%d, sig_n=%d, max_b=%d, max_g=%d, max_n=%d";
static const char update_format[] = "update trc";

/* Values of net80211_node.phy_mode used here. */
enum {
    PHY_MODE_11B = 1,
    PHY_MODE_11BG = 2,
    PHY_MODE_LR = 4,
    PHY_MODE_5 = 5,                 /* takes sig_g like 11b/g; not otherwise named */
};

/*
 * Pick the highest of the n/g/b candidate rates, set the phy mode that goes
 * with it, and clear the candidates. When the rate or signal changes and bit 2
 * of byte +0xa is set, log the change and, for the running STA's own BSS
 * node, push the new rate to the hardware with ic_set_sta().
 */
void ieee80211_set_max_rate(struct net80211_node *node)
{
    const int old_phy = node->phy_mode;
    if (old_phy == PHY_MODE_LR)
        return;

    const int max_n = node->max_n;
    const int max_g = node->max_g;
    const int old_rate = node->max_rate;

    node->max_rate = max_n;
    if (max_n < max_g) {
        node->max_rate = max_g;
        node->phy_mode = PHY_MODE_11BG;
    }

    const int max_b = node->max_b;
    if (node->max_rate < max_b) {
        node->max_rate = max_b;
        node->phy_mode = PHY_MODE_11B;
    }

    const int phy = node->phy_mode;
    const int signal = phy == PHY_MODE_11B ? node->sig_b :
                       (phy == PHY_MODE_11BG || phy == PHY_MODE_5) ? node->sig_g :
                       node->sig_n;

    if ((node->reserved_00a[0] & 4) != 0) {
        const int rate = node->max_rate;
        const int old_signal = node->sig;

        if (rate != old_rate || signal != old_signal) {
            wifi_log(1, 8, 4, rate_change_format,
                     old_rate, old_phy, old_signal, rate, phy, signal);
            wifi_log(1, 8, 4, rate_candidates_format,
                     node->sig_b, node->sig_g, node->sig_n,
                     node->max_b, node->max_g, node->max_n);

            const struct net80211_vap *vap = node->vap;
            node->sig = signal;

            if (vap != NULL && vap->bss == node &&
                vap->state == NET80211_S_RUN) {
                wifi_log(1, 8, 4, update_format);
                ic_set_sta(1, node);
            }

            goto clear_candidates;
        }
    }

    node->sig = signal;

clear_candidates:
    memset(&node->max_b, 0, 2);     /* max_b, max_g */
    node->max_n = 0;
    memset(&node->sig_b, 0, 2);     /* sig_b, sig_g */
    node->sig_n = 0;
}
