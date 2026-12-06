/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_ie[58];
extern uint8_t s_mesh_rcandidate[10];

extern void esp_mesh_ie_update_rssi(uint32_t);
extern uint32_t esp_mesh_match_self(const uint8_t *);
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");

uint32_t mesh_update_rcandidate_rssi(uint32_t mode)
{
    esp_mesh_ie_update_rssi(mode);

    if (esp_mesh_match_self(s_mesh_rcandidate) != 0) {
        s_mesh_rcandidate[6] = g_mesh_ie[29];
    } else {
        size_t offset = mode == 0 ? 31u : 38u;
        if (mesh_memcmp(s_mesh_rcandidate, g_mesh_ie + offset, 6) == 0)
            s_mesh_rcandidate[6] = g_mesh_ie[offset + 6];
    }

    if (esp_mesh_match_self(s_mesh_rcandidate) == 0) {
        __asm__ volatile ("sh zero, 8(%0)\n\t"
                          "sb zero, 7(%0)"
                          :
                          : "r"(s_mesh_rcandidate)
                          : "memory");
    }

    return 0;
}
