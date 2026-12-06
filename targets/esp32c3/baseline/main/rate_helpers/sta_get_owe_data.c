/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/nvs.h"

uint8_t *sta_get_owe_data(void)
{
    return g_wifi_nvs->sta_owe_data;
}
