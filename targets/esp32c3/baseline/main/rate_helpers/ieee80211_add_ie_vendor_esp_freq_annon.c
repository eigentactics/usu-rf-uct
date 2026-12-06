/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern const uint8_t g_espnow_user_oui[3];

uint8_t *ieee80211_add_ie_vendor_esp_freq_annon(uint8_t *ie,
                                              uint8_t first,
                                              uint8_t second,
                                              uint16_t frequency)
{
    ie[0] = 0xdd;
    ie[1] = 9;
    memcpy(ie + 2, g_espnow_user_oui, 3);

    ie[5] = 3;
    ie[9] = (uint8_t)frequency;
    ie[7] = first;
    ie[8] = second;
    ie[10] = (uint8_t)(frequency >> 8);
    ie[6] = 1;

    return ie + 11;
}
