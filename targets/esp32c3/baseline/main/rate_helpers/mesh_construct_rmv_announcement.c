/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_self_sta_addr[6];

uint32_t mesh_construct_rmv_announcement(uint32_t destination,
                                         uint32_t value,
                                         uint32_t reason)
{
    uint8_t *out = (uint8_t *)(uintptr_t)destination;
    uint8_t full[151];
    uint8_t compact[8];
    size_t payload_size;

    /* Keep the library calls even when compiling with builtins enabled. */
    void *(*volatile fill)(void *, int, size_t) = memset;
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    fill(full, 0, sizeof full);

    if (g_mesh_topology == 0) {
        copy(full + 1, g_mesh_self_sta_addr, 6);
        full[7] = (uint8_t)reason;
        copy(out, full, sizeof full);
        payload_size = sizeof full;
    } else {
        compact[0] = 0;
        compact[1] = 0;
        copy(compact + 2, g_mesh_self_sta_addr, 6);
        if (reason != 0)
            compact[2] = (uint8_t)reason;
        copy(out, compact, sizeof compact);
        payload_size = sizeof compact;
    }

    out[payload_size] = (uint8_t)value;
    out[payload_size + 1] = (uint8_t)(value >> 8);
    return 0;
}
