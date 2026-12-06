/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t g_mesh_topology;

extern void *mesh_quick_copy(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint16_t mesh_quick_u16 __attribute__((__may_alias__));

uint32_t ieee80211_mesh_quick_get(void *ie, void *selector, uint32_t result)
{
    const unsigned char *src = ie;
    uintptr_t field = (uintptr_t)selector;
    unsigned char *dst = (unsigned char *)(uintptr_t)result;
    unsigned offset;

    if (src == NULL || result == 0 ||
        (esp_mesh_appie[0] | esp_mesh_appie[1] |
         esp_mesh_appie[2] | esp_mesh_appie[3]) == 0)
        return 258;

    if (field > 24)
        return UINT32_MAX;

    /* .L197 was not included; selector order is inferred from the case labels. */
    switch (field) {
    case 0:  offset = 7;  goto copy_byte;
    case 1:  offset = 8;  goto copy_six;
    case 2:
    case 3:
        if (g_mesh_topology == 0) {
            offset = 14 + (unsigned)(field - 2);
            goto copy_byte;
        }
        offset = 58 + 2 * (unsigned)(field - 2);
        *(mesh_quick_u16 *)dst =
            (uint16_t)(src[offset] | ((unsigned)src[offset + 1] << 8));
        return 0;
    case 4:  offset = 16; goto copy_byte;
    case 5:  offset = 17; goto copy_byte;
    case 6:  offset = 18; goto copy_byte;
    case 7:  offset = 19; goto copy_byte;
    case 8:  offset = 20; goto copy_pair;
    case 9:  offset = 22; goto copy_pair;
    case 10: offset = 24; goto copy_pair;
    case 11: offset = 26; goto copy_pair;
    case 12: offset = 28; goto copy_byte;
    case 13: offset = 29; goto copy_byte;
    case 14: offset = 30; goto copy_byte;
    case 15: offset = 31; goto copy_six;
    case 16: offset = 37; goto copy_byte;
    case 17: offset = 38; goto copy_six;
    case 18: offset = 44; goto copy_byte;
    case 19: offset = 45; goto copy_byte;
    case 20: offset = 51; goto copy_six;
    case 21: offset = 57; goto copy_byte;
    case 22: offset = 46; goto copy_pair;
    case 23: offset = 48; goto copy_pair;
    case 24: offset = 50; goto copy_byte;
    default: return UINT32_MAX;
    }

copy_byte:
    dst[0] = src[offset];
    return 0;

copy_pair:
    dst[0] = src[offset];
    dst[1] = src[offset + 1];
    return 0;

copy_six:
    mesh_quick_copy(dst, src + offset, 6);
    return 0;
}
