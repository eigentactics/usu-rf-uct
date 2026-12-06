/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

void esp_wifi_set_sigma_internal(uint8_t sigma)
{
    g_ic.sigma_mode = sigma;
}
