/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_rmv_opt[77];
extern uint32_t mesh_malloc_rmv_announcement(uint16_t *, uint32_t, uint32_t);
extern void mesh_construct_rmv_announcement(uint32_t, uint32_t, uint32_t);
extern void mesh_free(uint32_t, const char *, unsigned);

uint32_t mesh_pack_rmv_announcement(uint32_t index, uint32_t length_addr,
                                    uint32_t arg2, uint32_t arg3)
{
    static const char caller[] = "mesh_pack_rmv_announcement";
    uint16_t local_length = 0;
    uint16_t *length = length_addr != 0
        ? (uint16_t *)(uintptr_t)length_addr
        : &local_length;

    uint32_t announcement = mesh_malloc_rmv_announcement(length, arg2, arg3);
    if (announcement == 0)
        return 0;

    mesh_construct_rmv_announcement(announcement, arg2, arg3);

    volatile uint8_t *option = g_mesh_rmv_opt + (index * UINT32_C(7));
    option[0] = 4;

    uint16_t packed_length = *(const volatile uint16_t *)length;
    uint32_t previous = (uint32_t)option[4] << 8;
    option[1] = (uint8_t)packed_length;
    option[2] = (uint8_t)(packed_length >> 8);
    previous |= (uint32_t)option[3];
    previous |= (uint32_t)option[6] << 24;
    previous |= (uint32_t)option[5] << 16;

    if (previous != 0)
        mesh_free(previous, caller, 660);

    option[4] = (uint8_t)(announcement >> 8);
    option[5] = (uint8_t)(announcement >> 16);
    option[3] = (uint8_t)announcement;
    option[6] = (uint8_t)(announcement >> 24);

    return announcement;
}
