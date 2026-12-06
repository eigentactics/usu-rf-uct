/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/nvs.h"
#include "net80211/regdomain.h"

/* Number of allowed channels; 14 under WIFI_COUNTRY_POLICY_AUTO. */
uint8_t ieee80211_regdomain_chan_num(uint32_t unused)
{
    uint32_t policy;

    (void)unused;
    memcpy(&policy, &g_wifi_nvs->country.policy, sizeof policy);
    if (policy == WIFI_COUNTRY_POLICY_AUTO)
        return 14;

    return ieee80211_regdomain_get_country()->nchan;
}
