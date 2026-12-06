/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/nvs.h"

/* The SoftAP PMK is the last 32 bytes of "ap.pmk_info" (+1300). */
uint8_t *esp_wifi_ap_get_prof_pmk_internal(void)
{
    return &g_wifi_nvs->ap_pmk_info[100];
}
