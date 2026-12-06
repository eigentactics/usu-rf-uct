/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64] __attribute__((aligned(4)));
extern uint32_t g_mesh_topology;
extern uint8_t mesh_w51_mesh_sub_ie_3[16] __attribute__((aligned(2)));

extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint16_t read_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

uint32_t mesh_get_sub_ie(void *arg0, void *arg1, void *arg2, void *arg3)
{
    (void)arg0;
    (void)arg1;
    (void)arg2;
    (void)arg3;

    const uint8_t *src = (const uint8_t *)(uintptr_t)
        *(const alias_u32 *)(const void *)esp_mesh_appie;
    uint8_t *dst = mesh_w51_mesh_sub_ie_3;

    *(alias_u16 *)(void *)dst =
        g_mesh_topology == 0 ? src[17] : read_le16(src + 62);
    *(alias_u16 *)(void *)(dst + 2) = read_le16(src + 22);
    dst[4] = src[30];
    dst[5] = src[32];
    mesh_copy(dst + 6, src + 33, 6);
    dst[12] = src[39];
    dst[13] = src[52];
    dst[14] = src[59];

    return (uint32_t)(uintptr_t)dst;
}
