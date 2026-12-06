/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

/* The peer's channel can carry HT40: secondary above for 1-9, below for 5-13. */
static int has_ht40_channel(const struct net80211_node *bss)
{
    unsigned first;
    switch (bss->chan[1]) {
    case WIFI_SECOND_CHAN_ABOVE:
        first = 1;
        break;
    case WIFI_SECOND_CHAN_BELOW:
        first = 5;
        break;
    default:
        return 0;
    }

    return (uint8_t)(bss->chan[0] - first) <= 8;
}

/*
 * Whether the joined AP (STA or APSTA mode) or any associated station
 * (SoftAP or APSTA mode) is on an HT40-capable channel.
 */
int ieee80211_has_ht40_bss(void)
{
    const struct wifi_nvs *nvs = g_wifi_nvs;
    unsigned mode = nvs->opmode;

    /* WIFI_MODE_STA or WIFI_MODE_APSTA */
    if ((mode & 0xfdU) == WIFI_MODE_STA) {
        const struct net80211_vap *sta = net80211_sta_vap();
        if (sta != NULL) {
            const struct net80211_node *bss = sta->bss;
            if (bss != NULL && has_ht40_channel(bss))
                return 1;
        }
    }

    /* WIFI_MODE_AP or WIFI_MODE_APSTA */
    if (mode - WIFI_MODE_AP > 1U)
        return 0;

    struct net80211_vap *ap = net80211_ap_vap();
    if (ap == NULL)
        return 0;

    unsigned limit = nvs->ap_max_conn;
    for (uint8_t i = 1; i <= limit; ++i) {
        const struct net80211_node *sta = *net80211_ap_node_slot(ap, i);
        if (sta != NULL && sta->associd != 0 && has_ht40_channel(sta))
            return 1;
    }

    return 0;
}
