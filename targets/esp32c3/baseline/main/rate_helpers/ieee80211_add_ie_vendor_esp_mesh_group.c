/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t g_espnow_user_oui[3];

/* Use a separate C name to prevent builtin expansion of the external calls. */
extern void *mesh_group_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint8_t *ieee80211_add_ie_vendor_esp_mesh_group(uint8_t *dst, uint8_t group,
                                              const uint8_t *group_id)
{
    dst[0] = 0xdd;
    dst[1] = 12;
    mesh_group_memcpy(dst + 2, g_espnow_user_oui, 3);

    dst[5] = 2;
    dst[7] = group;
    dst[6] = 1;
    mesh_group_memcpy(dst + 8, group_id, 6);

    return dst + 14;
}
