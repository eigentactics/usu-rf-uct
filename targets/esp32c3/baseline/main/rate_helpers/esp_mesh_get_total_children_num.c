/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_conn_mutex;
extern uint8_t g_mesh_conn[712];
extern uint8_t mesh_route_table[80];

extern void mesh_mutex_lock(void *mutex, const char *function, int line);
extern void mesh_mutex_unlock(void *mutex, const char *function, int line);

uint32_t esp_mesh_get_total_children_num(void)
{
    static const char function[] = "esp_mesh_get_total_children_num";
    uint16_t total = 0;
    uint8_t active = 0;

    mesh_mutex_lock(mesh_conn_mutex, function, 134);

    for (unsigned i = 0; i < 10; ++i) {
        if (g_mesh_conn[64u * i + 6u] & 1u) {
            unsigned offset = 2u * i;
            uint16_t count = (uint16_t)(
                (uint32_t)mesh_route_table[offset] |
                ((uint32_t)mesh_route_table[offset + 1u] << 8));
            ++active;
            total = (uint16_t)(total + count);
        }
    }

    mesh_mutex_unlock(mesh_conn_mutex, function, 142);

    return (uint16_t)(total + active);
}
