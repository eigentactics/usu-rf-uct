/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/nvs.h"

uint8_t esp_wifi_sta_get_config_sae_pk_internal(void)
{
    return g_wifi_nvs->sta_sae_pk_mode;
}
