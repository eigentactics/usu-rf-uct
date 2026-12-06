/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_current_parent[92];
extern uint8_t MESH_ZERO_ADDR[6];

extern int mesh_parent_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

uint32_t is_mesh_last_parent(void *addr, void *unused,
                             uint32_t unused2, uint32_t unused3)
{
    (void)unused;
    (void)unused2;
    (void)unused3;

    if (addr == NULL)
        return 0;

    if (mesh_parent_memcmp(addr, g_mesh_current_parent, 6) != 0)
        return 0;

    return mesh_parent_memcmp(g_mesh_current_parent, MESH_ZERO_ADDR, 6) != 0;
}
