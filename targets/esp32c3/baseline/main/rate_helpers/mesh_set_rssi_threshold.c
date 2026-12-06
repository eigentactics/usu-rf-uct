/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_mesh_rssi_threshold[12];
extern void *mesh_threshold_copy(void *, const void *, size_t)
    __asm__("memcpy");

uint32_t mesh_set_rssi_threshold(void *threshold, void *unused1,
                                 uint32_t unused2, uint32_t unused3)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;

    if (threshold == NULL)
        return 258u;

    mesh_threshold_copy(s_mesh_rssi_threshold, threshold,
                        sizeof s_mesh_rssi_threshold);
    return 0u;
}
