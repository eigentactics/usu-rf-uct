/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_mesh_topology;
extern uint16_t g_mesh_max_layer;
extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;

extern uint32_t esp_wifi_vnd_mesh_get(void *ie, void *chain);
extern uint32_t esp_wifi_vnd_mesh_set(void *ie, void *chain);

typedef uint16_t mesh_halfword __attribute__((__may_alias__));

uint32_t esp_mesh_print_route_table(void)
{
    _Alignas(4) uint8_t ie[58];
    _Alignas(4) uint16_t chain[2];

    memset(ie, 0, sizeof ie);
    chain[0] = 0;
    chain[1] = 0;

    uint32_t result = esp_wifi_vnd_mesh_get(ie, chain);
    if (result != 0)
        return result;

    uint32_t topology = g_mesh_topology;
    uint32_t first = topology ? chain[0] : ie[14];
    uint32_t second = topology ? chain[1] : ie[15];
    uint32_t max_layer = g_mesh_max_layer;

    if (first + second == max_layer)
        return result;

    if (topology == 0) {
        g_mesh_ie[14] = (uint8_t)(max_layer - second);
        g_mesh_ie[15] = (uint8_t)second;
    } else {
        unsigned char *storage = (unsigned char *)&g_mesh_chain;
        *(mesh_halfword *)(void *)storage = (uint16_t)(max_layer - second);
        *(mesh_halfword *)(void *)(storage + 2) = (uint16_t)second;
    }

    return esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
}
