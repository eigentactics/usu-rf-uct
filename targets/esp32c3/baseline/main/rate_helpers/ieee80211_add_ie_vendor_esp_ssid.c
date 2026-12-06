/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern const uint8_t g_espnow_user_oui[3];
extern uint32_t g_mesh_init_ps_type;

uint8_t *ieee80211_add_ie_vendor_esp_ssid(uint8_t *dst,
                                       const uint8_t *ssid,
                                       uint8_t ssid_len)
{
    const uint32_t ps_type = g_mesh_init_ps_type;
    /* Preserve both external calls, even when ssid_len is zero. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    dst[0] = 0xdd;
    dst[1] = (uint8_t)(ssid_len + 7);
    copy(dst + 2, g_espnow_user_oui, 3);

    dst[6] = (uint8_t)(1 + (ps_type != 0));
    dst[8] = ssid_len;
    dst[5] = 6;
    dst[7] = 0;
    copy(dst + 9, ssid, ssid_len);

    return dst + (9 + ssid_len);
}
