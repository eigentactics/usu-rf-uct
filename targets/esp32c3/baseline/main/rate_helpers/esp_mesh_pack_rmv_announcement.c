/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_conn[712];
extern uint8_t mesh_route_table[80];

extern uint32_t mesh_pack_rmv_announcement(uint32_t, uint16_t *,
                                           uint32_t, uint32_t);
extern void mesh_fill_rmv_sub_child(uint32_t, uint8_t *,
                                   uint32_t, uint32_t);

static uint16_t route_count(uint32_t index)
{
    const uint8_t *p = mesh_route_table + 2u * index;
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

uint32_t esp_mesh_pack_rmv_announcement(uint32_t index, uint32_t output,
                                       uint32_t arg2, uint32_t arg3,
                                       uint32_t arg4)
{
    uint16_t packed_length = 0;
    uint16_t total = 0;
    uint32_t flat_base = 0;
    uint32_t tree_base = 0;

    (void)arg2;
    (void)arg3;
    (void)arg4;

    if ((uint8_t)g_mesh_is_root != 0)
        return 0;

    if (index < g_mesh_ext_cfg[189]) {
        total = (uint16_t)(route_count(index) + 1u);
    } else {
        for (uint32_t i = 0; i < 10; ++i) {
            if (g_mesh_conn[64u * i + 6u] & 1u)
                total = (uint16_t)(total + route_count(i) + 1u);
        }
        index = 10;
    }

    if (total == 0)
        return 0;

    const uint32_t topology = g_mesh_topology;
    const uint32_t limit = topology ? 162u : 139u;
    const uint32_t count = total < limit ? total : limit;
    const uint32_t base =
        mesh_pack_rmv_announcement(index, &packed_length, count, 0);
    if (base == 0)
        return 0x4007u;

    uint32_t child_offset;
    if (topology != 0) {
        tree_base = base;
        child_offset = 10;
    } else {
        flat_base = base;
        child_offset = 153;
    }

    mesh_fill_rmv_sub_child(index,
                           (uint8_t *)(uintptr_t)(base + child_offset),
                           count, total);

    const uint32_t result_base = g_mesh_topology ? tree_base : flat_base;
    uint8_t *out = (uint8_t *)(uintptr_t)output;
    out[4] = (uint8_t)(result_base >> 8);
    out[5] = (uint8_t)(result_base >> 16);
    const uint16_t length = packed_length;
    out[3] = (uint8_t)result_base;
    out[1] = (uint8_t)length;
    out[6] = (uint8_t)(result_base >> 24);
    out[2] = (uint8_t)(length >> 8);
    return 0;
}
