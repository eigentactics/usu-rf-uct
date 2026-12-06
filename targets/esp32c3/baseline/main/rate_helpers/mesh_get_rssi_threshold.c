/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t s_mesh_rssi_threshold[12];

uint32_t mesh_get_rssi_threshold(void *out, void *unused1,
                                 uint32_t unused2, uint32_t unused3)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;

    if (out == NULL)
        return 258u;

    /* Keep the external call even when memcpy is a compiler builtin. */
    extern void *mesh_threshold_copy(void *, const void *, size_t)
        __asm__("memcpy");
    mesh_threshold_copy(out, s_mesh_rssi_threshold,
                        sizeof s_mesh_rssi_threshold);
    return 0u;
}
