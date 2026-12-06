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

extern int wifi_check_chan_param(uint8_t, uint8_t);

/* secondary: 1 = HT40 above, 2 = HT40 below (wifi_second_chan_t). */
int ieee80211_phy_2nd_chan_is_valid(uint8_t secondary)
{
    if (secondary != 1 && secondary != 2)
        return 0;

    const struct wifi_nvs *nvs = g_wifi_nvs;
    uint8_t mode = nvs->opmode;

    if (mode == WIFI_MODE_STA || g_ic.ap_phymode[0] != 3 || g_ic.ap_phybw[0] == 1)
        return 0;

    if (mode == WIFI_MODE_APSTA) {
        const struct net80211_vap *sta = net80211_sta_vap();
        if (sta != NULL) {
            const struct net80211_node *bss = sta->bss;
            if (bss != NULL) {
                uint8_t current_secondary = bss->chan[1];

                if (current_secondary == 1) {
                    if ((uint8_t)(bss->chan[0] - 1) <= 8 && secondary == 2)
                        return 0;
                } else if (current_secondary == 2) {
                    if ((uint8_t)(bss->chan[0] - 5) <= 8 && secondary == 1)
                        return 0;
                }
            }
        }
    }

    return wifi_check_chan_param(nvs->ap_chan, secondary);
}
