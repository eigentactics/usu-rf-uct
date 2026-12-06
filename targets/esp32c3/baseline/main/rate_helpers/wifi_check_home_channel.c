/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdbool.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/config.h"

extern uint8_t *chm_get_home_channel(void);
extern int chm_get_band_from_chan(uint8_t);
extern int ieee80211_regdomain_check_ap_channel(uint8_t);
extern int ieee80211_regdomain_check_channel(uint8_t);
extern uint8_t ieee80211_regdomain_ap_min_chan(uint32_t);
extern void ieee80211_adjust_2nd_chan(void);
extern void _do_wifi_stop(uint8_t);
extern int _do_wifi_start(uint8_t);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);

int wifi_check_home_channel(void)
{
    const uint8_t *home = chm_get_home_channel();
    uint8_t channel = home[0];
    const uint8_t mode = g_wifi_nvs->opmode;
    (void)chm_get_band_from_chan(channel);
    channel = home[0];
    bool restart;
    if (mode == 2 || mode == 3) { /* WIFI_MODE_AP, WIFI_MODE_APSTA */
        restart = ieee80211_regdomain_check_ap_channel(channel) == 0;
    } else {
        restart = ieee80211_regdomain_check_channel(channel) == 0
                  && mode >= 1 && mode <= 4;
    }
    if (restart) {
        _do_wifi_stop(mode);
        const uint8_t min_channel = ieee80211_regdomain_ap_min_chan(1);
        (void)wifi_nvs_set(WIFI_NVS_ITEM_AP_CHAN, min_channel, g_ic.storage == 0);
    }
    ieee80211_adjust_2nd_chan();
    if (restart) {
        (void)_do_wifi_start(mode);
    }
    return wifi_nvs_commit();
}
