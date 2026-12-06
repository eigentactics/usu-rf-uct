/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t mesh_route_table[80];
extern void mesh_update_route_table(uint32_t, uint32_t, uint32_t);

/* Keep the external call even when the compiler recognizes memset. */
extern void *mesh_memset(void *, int, size_t) __asm__("memset");

uint32_t esp_mesh_delete_sub_children(void *child, void *sub_child,
                                      uint32_t unused2, uint32_t unused3)
{
    uint32_t child_index = (uint32_t)(uintptr_t)child;
    uint32_t sub_index = (uint32_t)(uintptr_t)sub_child;
    (void)unused2;
    (void)unused3;

    if (child_index == UINT32_MAX)
        return 0;

    if (sub_index == UINT32_MAX) {
        mesh_update_route_table(child_index, 1, 0);
    } else {
        const uint8_t *slot = mesh_route_table + (40u + 4u * child_index);
        uint32_t base = (uint32_t)slot[0]
                      | ((uint32_t)slot[1] << 8)
                      | ((uint32_t)slot[2] << 16)
                      | ((uint32_t)slot[3] << 24);
        uint32_t address = base + 6u * sub_index;

        mesh_memset((void *)(uintptr_t)address, 0, 6);
        mesh_update_route_table(child_index, 2, 1);
    }

    return 0;
}
