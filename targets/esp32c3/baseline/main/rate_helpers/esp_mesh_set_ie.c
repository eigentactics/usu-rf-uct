/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;

extern uint32_t esp_mesh_ie_update_rssi(void);
extern uint32_t esp_wifi_vnd_mesh_set(uint8_t *ie, void **chain);

uint32_t esp_mesh_set_ie(void)
{
    if (esp_mesh_ie_update_rssi() != 0)
        return 0;

    return esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
}
