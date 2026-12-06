/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"
#include "net80211/nvs.h"

#define WIFI_NVS_IDX_AP_CHAN 26   /* "ap.chan" (wifi_nvs_cfg_init) */

extern int ieee80211_regdomain_check_ap_channel(uint8_t);
extern uint8_t ieee80211_regdomain_ap_min_chan(uint8_t);
extern int wifi_nvs_set(uint8_t, uintptr_t, uint8_t);

/* An ap.chan outside the country's SoftAP range becomes its lowest channel. */
int wifi_nvs_validate_ap_chan(void)
{
    if (ieee80211_regdomain_check_ap_channel(g_wifi_nvs->ap_chan) == 0) {
        uint8_t min_chan = ieee80211_regdomain_ap_min_chan(1);
        (void)wifi_nvs_set(WIFI_NVS_IDX_AP_CHAN, (uintptr_t)min_chan, g_ic.storage == 0);
    }
    return 0;
}
