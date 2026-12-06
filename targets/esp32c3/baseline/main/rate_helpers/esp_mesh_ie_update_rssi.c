/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_ie[58];
extern uint8_t g_is_wifi_connected;

extern uint32_t esp_wifi_vnd_mesh_get(uint8_t *ie, uint32_t selector);
extern uint32_t esp_mesh_match_self(const uint8_t *addr);
extern void *mesh_rssi_memset(void *dst, int value, size_t size)
    __asm__("memset");

uint32_t esp_mesh_ie_update_rssi(void)
{
    _Alignas(4) uint8_t ie[58];
    const uint8_t invalid_rssi = 0x88; /* Signed byte -120. */

    mesh_rssi_memset(ie, 0, sizeof ie);
    uint32_t status = esp_wifi_vnd_mesh_get(ie, 0);
    if (status != 0)
        return status;

    if (ie[28] != invalid_rssi)
        g_mesh_ie[28] = ie[28];

    if (ie[29] != invalid_rssi)
        g_mesh_ie[29] = ie[29];

    if (ie[37] != invalid_rssi &&
        (g_is_wifi_connected != 0 ||
         esp_mesh_match_self(g_mesh_ie + 31) == 0))
        g_mesh_ie[37] = ie[37];

    if (ie[44] != invalid_rssi &&
        esp_mesh_match_self(g_mesh_ie + 38) == 0)
        g_mesh_ie[44] = ie[44];

    return status;
}
