/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_topology;

extern void *mesh_chain_header_add_ttl(uint16_t ttl);
extern void mesh_add_option(void *header, uint32_t type, void *option);

uint32_t mesh_send_process_topo(void *packet)
{
    uint8_t *bytes = packet;
    uint16_t ttl = (uint16_t)(2u * g_mesh_max_layer - 1u);

    if (g_mesh_topology == 0) {
        bytes[4] = (uint8_t)ttl;
    } else {
        bytes[4] = 0;
        void *header = mesh_chain_header_add_ttl(ttl);
        mesh_add_option(header, 1u, bytes + (g_mesh_topology == 0 ? 23 : 28));
    }

    return 0;
}
