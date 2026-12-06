/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *mesh_head_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

uint32_t ieee80211_add_ie_esp_mesh_head(void *dst, uint32_t type,
                                       uint32_t flags, uint32_t length,
                                       uint32_t extra)
{
    _Alignas(4) static const uint8_t oui[4] = {0x18, 0xfe, 0x34, 0x00};
    uint8_t *p = dst;

    p[0] = 0xdd;
    p[1] = (uint8_t)length;
    mesh_head_memcpy(p + 2, oui, 3);
    p[5] = (uint8_t)type;
    p[6] = (uint8_t)((flags << 1) | extra);

    return (uint32_t)(uintptr_t)(p + 7);
}
