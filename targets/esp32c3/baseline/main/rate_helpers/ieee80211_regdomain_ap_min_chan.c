/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/nvs.h"
#include "net80211/regdomain.h"

/* First channel the SoftAP may use, falling back to the configured one. */
uint8_t ieee80211_regdomain_ap_min_chan(uint32_t unused)
{
    (void)unused;
    uint8_t min_chan = ieee80211_regdomain_get_country()->schan;
    if (min_chan == 0)
        min_chan = g_wifi_nvs->country.schan;
    return min_chan;
}
