/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t g_espnow_user_oui[3];

/* Use the external memcpy symbol without allowing builtin expansion. */
extern void *esp_manufacturer_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

uint8_t *ieee80211_add_ie_vendor_esp_manufacturer(
    uint8_t *dst, const uint8_t *manufacturer,
    const uint8_t *payload, uint8_t payload_len)
{
    dst[1] = (uint8_t)(payload_len + 8u);
    dst[0] = 0xddu;
    esp_manufacturer_memcpy(dst + 2, g_espnow_user_oui, 3);

    dst[5] = 0xddu;
    dst[6] = 1;
    esp_manufacturer_memcpy(dst + 7, manufacturer, 3);

    if (payload_len != 0 && payload != NULL)
        esp_manufacturer_memcpy(dst + 10, payload, payload_len);

    return dst + (10u + payload_len);
}
