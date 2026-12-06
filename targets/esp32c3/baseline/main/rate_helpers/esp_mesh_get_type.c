/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_standalone_sta;
extern uint32_t g_mesh_is_root;
extern uint8_t g_is_wifi_connected;
extern uint8_t g_mesh_ie[58];
extern uint16_t g_mesh_max_layer;

uint32_t esp_mesh_get_type(void)
{
    const uint8_t standalone = *(const volatile uint8_t *)&g_is_standalone_sta;
    /* The original loads only the low byte of this little-endian word. */
    const unsigned char root = *(const volatile unsigned char *)&g_mesh_is_root;

    if (standalone != 0)
        return 3u + root;
    if (root != 0)
        return 1u;
    if (*(const volatile uint8_t *)&g_is_wifi_connected == 0)
        return 0u;

    const uint8_t layer = *(const volatile uint8_t *)&g_mesh_ie[15];
    const uint16_t max_layer = *(const volatile uint16_t *)&g_mesh_max_layer;

    return layer < max_layer ? 2u : 3u;
}
