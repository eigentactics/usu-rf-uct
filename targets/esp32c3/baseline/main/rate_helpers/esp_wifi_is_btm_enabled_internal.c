/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/nvs.h"

int esp_wifi_is_btm_enabled_internal(void)
{
    return g_wifi_nvs->sta_btm_e != 0;
}
