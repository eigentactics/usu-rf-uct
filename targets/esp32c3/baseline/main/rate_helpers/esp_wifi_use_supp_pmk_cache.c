/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

uint8_t esp_wifi_use_supp_pmk_cache(void)
{
    return g_ic.use_supp_pmk_cache;
}
