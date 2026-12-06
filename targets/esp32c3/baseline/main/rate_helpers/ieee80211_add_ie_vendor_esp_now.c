/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern const uint8_t g_espnow_user_oui[3];

uint8_t *ieee80211_add_ie_vendor_esp_now(uint8_t *dst,
                                       const uint8_t *src,
                                       uint16_t remaining)
{
    /* Preserve both external memcpy calls, even for a zero-length payload. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    for (;;) {
        uint16_t chunk = remaining > 250u ? 250u : remaining;

        dst[1] = (uint8_t)(chunk + 5u);
        dst[0] = 0xddu;
        copy(dst + 2, g_espnow_user_oui, 3u);
        dst[6] = chunk < remaining ? 0x12u : 0x02u;
        dst[5] = 4u;
        copy(dst + 7, src, chunk);

        dst += chunk + 7u;
        remaining = (uint16_t)(remaining - chunk);
        if (remaining == 0u)
            return dst;
        src += chunk;
    }
}
