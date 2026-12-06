/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

int esp_wifi_sta_set_reset_nvs_pmk_internal(uint8_t value)
{
    g_ic.sta_security.reset_nvs_pmk = value;
    return 0;
}
