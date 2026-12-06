/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t g_espnow_user_oui[3];

/* Use a distinct C name so the compiler does not inline the memcpy call. */
extern void *espnow_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint8_t *ieee80211_add_ie_vendor_esp_now_head(uint8_t *out, uint8_t type,
                                           uint8_t low, uint8_t high,
                                           uint8_t length)
{
    out[0] = 0xdd;
    out[1] = length;
    espnow_memcpy(out + 2, g_espnow_user_oui, 3);
    out[5] = type;
    out[6] = (uint8_t)(((unsigned)high << 4) | (low & 0x0fu));
    return out + 7;
}
