/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/nvs.h"

extern int ieee80211_is_40mhz_valid_bw(uint8_t);
extern void wifi_log(int, int, int, const char *, ...);

/* bw is wifi_bandwidth_t (1 = HT20, 2 = HT40); band 1 = 2.4 GHz, 2 = 5 GHz. */
int wifi_phy_bw_is_valid(uint32_t iface, uint32_t bw, uint32_t band)
{
    if (iface > 1u || bw - 1u > 1u)
        return 0;
    const struct wifi_nvs *nvs = g_wifi_nvs;
    uint8_t mode = nvs->opmode;
    uint8_t phymode;
    if (iface == 0u) { /* WIFI_IF_STA */
        if ((mode & 0xfdu) != 1u)
            return 0;
        phymode = band == 1u ? nvs->sta_phym : nvs->sta_phym5g;
    } else { /* WIFI_IF_AP */
        if ((uint8_t)(mode - 2u) > 1u)
            return 0;
        phymode = band == 1u ? nvs->ap_phym : nvs->ap_phym5g;
    }
    if (phymode != 3u && bw != 1u) /* 40 MHz needs 11n */
        return 0;
    int valid = ieee80211_is_40mhz_valid_bw(1);
    if (valid != 0)
        return valid;
    if (bw == 2u) {
        wifi_log(1, 2, 2, "bandwidth is not valid according to country");
        return 0;
    }
    return 1;
}
