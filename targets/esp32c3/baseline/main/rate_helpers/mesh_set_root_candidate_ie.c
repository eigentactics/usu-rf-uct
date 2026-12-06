/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_ie[58];
extern void mesh_update_ie_rssi(uint32_t, void *, int32_t, int8_t *);

/* Keep these as external calls rather than compiler built-ins. */
extern void *mesh_ie_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *mesh_ie_fill(void *, int, size_t) __asm__("memset");

uint32_t mesh_set_root_candidate_ie(void *addr, void *rssi_arg,
                                    uint32_t flags, uint32_t slot)
{
    int8_t rssi = (int8_t)(uint8_t)(uintptr_t)rssi_arg;
    uint8_t *candidate = g_mesh_ie + (slot != 0 ? 38 : 31);

    if (addr != NULL) {
        mesh_update_ie_rssi(slot, addr, rssi, &rssi);
        mesh_ie_copy(candidate, addr, 6);
    } else {
        mesh_ie_fill(candidate, 0, 6);
        rssi = -120;
    }

    candidate[6] = (uint8_t)rssi;
    g_mesh_ie[45] = (uint8_t)flags;
    return 0;
}
