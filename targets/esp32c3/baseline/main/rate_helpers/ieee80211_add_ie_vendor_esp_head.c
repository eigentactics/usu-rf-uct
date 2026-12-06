/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern const uint8_t g_espnow_user_oui[3];

uint8_t *ieee80211_add_ie_vendor_esp_head(uint8_t *dst, uint8_t type,
                                       uint8_t subtype, uint8_t length)
{
    /* Keep the external memcpy call even when built-in expansion is enabled. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    dst[0] = 0xdd;
    dst[1] = length;
    copy(dst + 2, g_espnow_user_oui, 3);
    dst[5] = type;
    dst[6] = subtype;

    return dst + 7;
}
