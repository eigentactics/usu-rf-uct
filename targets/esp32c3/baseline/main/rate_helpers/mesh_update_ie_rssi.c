/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint32_t esp_wifi_vnd_mesh_get(void *, uint32_t);
extern uint32_t esp_mesh_match_self(void *);

/* Use aliases so the compiler preserves the original library calls. */
extern void *mesh_rssi_memset(void *, int, size_t) __asm__("memset");
extern int mesh_rssi_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

uint32_t mesh_update_ie_rssi(void *selector, void *addr,
                             void *previous_rssi, void *out)
{
    _Alignas(4) int8_t ie[58];
    int32_t rssi;

    mesh_rssi_memset(ie, 0, sizeof ie);
    if (esp_wifi_vnd_mesh_get(ie, 0) != 0)
        return 0;

    if (esp_mesh_match_self(addr) != 0) {
        rssi = ie[29];
        if (rssi == -120)
            return 0;
    } else {
        size_t offset = selector == NULL ? 31 : 38;

        if (mesh_rssi_memcmp(addr, ie + offset, 6) != 0)
            return 0;
        rssi = ie[offset + 6];
    }

    if ((uint32_t)rssi != (uintptr_t)previous_rssi)
        *(unsigned char *)out = (unsigned char)rssi;

    return 0;
}
