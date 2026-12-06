/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

uint8_t esp_wifi_sta_get_pairwise_cipher_internal(void)
{
    return g_ic.sta_security.pairwise_cipher;
}
