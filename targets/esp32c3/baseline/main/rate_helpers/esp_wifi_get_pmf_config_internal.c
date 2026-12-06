/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/nvs.h"

/* out is wifi_pmf_config_t { bool capable; bool required; }. */
void esp_wifi_get_pmf_config_internal(uint8_t *out, uint32_t interface)
{
    const uint8_t *pmf = interface == 0 ? &g_wifi_nvs->sta_pmf_e : &g_wifi_nvs->ap_pmf_e;

    out[1] = (uint8_t)(pmf[1] != 0); /* sta_pmf_r / ap_pmf_r */
    out[0] = (uint8_t)(pmf[0] != 0);
}
