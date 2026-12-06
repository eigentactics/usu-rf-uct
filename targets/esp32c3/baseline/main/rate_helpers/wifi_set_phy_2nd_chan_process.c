/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/nvs.h"

extern int ieee80211_phy_2nd_chan_is_valid(uint8_t);
extern void _do_wifi_stop(uint8_t);
extern int ieee80211_set_phy_2nd_chan(uint8_t);
extern int _do_wifi_start(uint8_t);

int wifi_set_phy_2nd_chan_process(void *arg)
{
    uint8_t channel = ((const uint8_t *)arg)[8];
    int result = ieee80211_phy_2nd_chan_is_valid(channel);
    if (result != 0 && channel != g_wifi_nvs->ap_sndchan) {
        _do_wifi_stop(2); /* WIFI_MODE_AP */
        result = ieee80211_set_phy_2nd_chan(channel);
        (void)_do_wifi_start(2);
    }
    return result;
}
