/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/nvs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

uint8_t esp_wifi_get_config_sae_pwe_h2e_internal(uint32_t interface)
{
    switch (interface) {
    case 0: /* WIFI_IF_STA */
        return g_wifi_nvs->sta_sae_h2e;
    case 1: /* WIFI_IF_AP */
        return g_wifi_nvs->ap_sae_h2e;
    default:
        wifi_log(1u, 4u, 1u, "Wrong interface provided to get SAE PWE value");
        return 0;
    }
}
