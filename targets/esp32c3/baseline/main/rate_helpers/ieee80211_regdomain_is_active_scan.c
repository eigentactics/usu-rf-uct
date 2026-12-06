/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/nvs.h"
#include "net80211/regdomain.h"

/*
 * Under WIFI_COUNTRY_POLICY_AUTO only channels 1..11, allowed everywhere,
 * are scanned actively; a manual country allows active scans on all.
 */
int ieee80211_regdomain_is_active_scan(uint32_t channel)
{
    uint32_t policy;

    memcpy(&policy, &g_wifi_nvs->country.policy, sizeof policy);
    return policy != WIFI_COUNTRY_POLICY_AUTO || channel < 12u;
}
