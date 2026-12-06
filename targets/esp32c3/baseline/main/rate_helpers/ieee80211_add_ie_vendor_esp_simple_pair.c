/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t g_espnow_user_oui[3];

/* Bind to memcpy without letting the compiler inline the fixed-size copy. */
extern void *esp_simple_pair_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

uint8_t *ieee80211_add_ie_vendor_esp_simple_pair(
    uint8_t *dst, uint8_t field0, uint8_t field1, uint8_t field2,
    uint8_t field3, const uint8_t *payload, uint8_t payload_len)
{
    dst[0] = 0xdd;
    dst[1] = (uint8_t)(payload_len + 9u);
    esp_simple_pair_memcpy(dst + 2, g_espnow_user_oui, 3);

    dst[5] = 5;
    dst[7] = field0;
    dst[8] = field1;
    dst[9] = field2;
    dst[10] = field3;
    dst[6] = 1;

    esp_simple_pair_memcpy(dst + 11, payload, payload_len);
    return dst + (11u + payload_len);
}
