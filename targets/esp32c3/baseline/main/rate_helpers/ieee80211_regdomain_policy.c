/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/regdomain.h"

uint32_t ieee80211_regdomain_policy(void)
{
    const struct wifi_country *country = ieee80211_regdomain_get_country();
    uint32_t policy;

    memcpy(&policy, &country->policy, sizeof policy);
    return policy;
}
