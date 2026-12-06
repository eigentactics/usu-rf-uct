/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t g_mesh_topology;
extern void ieee80211_vnd_mesh_update_beacon(unsigned int);

/* Keep the six-byte copies as calls to the external memcpy symbol. */
extern void *mesh_quick_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

static void mesh_quick_copy_pair(uint8_t *dst, const uint8_t *src)
{
    dst[0] = src[0];
    dst[1] = src[1];
}

static void mesh_quick_set_topology_field(uint8_t *dst, const uint8_t *src,
                                          size_t narrow, size_t wide)
{
    if (g_mesh_topology == 0) {
        dst[narrow] = src[0];
    } else {
        /* The original halfword load reads both bytes before either store. */
        const uint8_t lo = src[0];
        const uint8_t hi = src[1];
        dst[wide] = lo;
        dst[wide + 1] = hi;
    }
}

static int mesh_quick_signed_byte(uint8_t value)
{
    return value < 128 ? (int)value : (int)value - 256;
}

uint32_t ieee80211_mesh_quick_set(void *record, void *selector,
                                  uint32_t value_addr)
{
    uint8_t *dst = record;
    const uint8_t *src;
    const uintptr_t field = (uintptr_t)selector;

    if (dst == NULL || value_addr == 0)
        return 258;

    if ((esp_mesh_appie[0] | esp_mesh_appie[1] |
         esp_mesh_appie[2] | esp_mesh_appie[3]) == 0)
        return 258;

    if (field > 24)
        return UINT32_MAX;

    src = (const uint8_t *)(uintptr_t)value_addr;

    /*
     * The .L151 table entries are not shown. Selector order is inferred
     * from the handler layout.
     */
    switch (field) {
    case 0:  dst[7] = src[0]; break;
    case 1:  mesh_quick_memcpy(dst + 8, src, 6); break;
    case 2:  mesh_quick_set_topology_field(dst, src, 14, 58); break;
    case 3:  mesh_quick_set_topology_field(dst, src, 15, 60); break;
    case 4:  dst[16] = src[0]; break;
    case 5:  dst[17] = src[0]; break;
    case 6:  dst[18] = src[0]; break;
    case 7:  dst[19] = src[0]; break;
    case 8:  mesh_quick_copy_pair(dst + 20, src); break;
    case 9:  mesh_quick_copy_pair(dst + 22, src); break;
    case 10: mesh_quick_copy_pair(dst + 24, src); break;
    case 11: mesh_quick_copy_pair(dst + 26, src); break;
    case 12: dst[28] = src[0]; break;
    case 13: {
        const int old = mesh_quick_signed_byte(dst[29]);
        int next = mesh_quick_signed_byte(src[0]);

        if (old != next) {
            if (old != 0 && old != -120 && next != -120)
                next = (13 * old + 3 * next) / 16;
            dst[29] = (uint8_t)next;
        }
        break;
    }
    case 14: dst[30] = src[0]; break;
    case 15: mesh_quick_memcpy(dst + 31, src, 6); break;
    case 16: dst[37] = src[0]; break;
    case 17: mesh_quick_memcpy(dst + 38, src, 6); break;
    case 18: dst[44] = src[0]; break;
    case 19: dst[45] = src[0]; break;
    case 20: mesh_quick_memcpy(dst + 51, src, 6); break;
    case 21: dst[57] = src[0]; break;
    case 22: mesh_quick_copy_pair(dst + 46, src); break;
    case 23: mesh_quick_copy_pair(dst + 48, src); break;
    case 24: dst[50] = src[0]; break;
    }

    ieee80211_vnd_mesh_update_beacon(1);
    return 0;
}
