/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/nvs.h"

int esp_wifi_is_wpa3_compatible_mode_enabled(uint32_t interface)
{
    if (interface == 1u) /* WIFI_IF_AP */
        return g_wifi_nvs->ap_wpa3_com != 0;
    if (interface != 0u) /* WIFI_IF_STA */
        return 0;
    const struct wifi_nvs *nvs = g_wifi_nvs;
    if (nvs->sta_wpa3_com_d != 0)
        return 0;
    return nvs->sta_pmf_e != 0;
}
