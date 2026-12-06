/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_mesh_is_root;
extern uint8_t csa_bssid[6];

extern uint32_t esp_mesh_switch_channel_internal(uint8_t channel,
                                                uint8_t secondary);
extern uint32_t esp_mesh_get_router_bssid(uint8_t *bssid);

static uintptr_t load_address_le(const unsigned char *p)
{
    return (uintptr_t)p[0]
         | ((uintptr_t)p[1] << 8)
         | ((uintptr_t)p[2] << 16)
         | ((uintptr_t)p[3] << 24);
}

uint32_t mesh_switch_channel(void *arg)
{
    const unsigned char *p = arg;
    uint8_t secondary = p[5];
    uint8_t channel = p[4];
    uint32_t result = esp_mesh_switch_channel_internal(channel, secondary);

    if (result != 0)
        return result;

    if ((uint8_t)g_mesh_is_root == 0 || load_address_le(p) == 0)
        return result;

    _Alignas(4) uint8_t router_bssid[6] = {0};
    (void)esp_mesh_get_router_bssid(router_bssid);

    const void *bssid = (const void *)load_address_le(p);
    if (memcmp(router_bssid, bssid, sizeof router_bssid) != 0)
        memcpy(csa_bssid, bssid, sizeof router_bssid);

    return result;
}
