/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_conn_mutex;

extern void mesh_mutex_lock(void *mutex, const char *caller, unsigned line);
extern void mesh_mutex_unlock(void *mutex, const char *caller, unsigned line);
extern void esp_mesh_lookup_route(uint32_t address, uint8_t *status, void *route);

uint32_t is_mesh_child(uint32_t address)
{
    static const char caller[] = "is_mesh_child";
    uint8_t status;
    _Alignas(4) uint16_t route[2];

    mesh_mutex_lock(mesh_conn_mutex, caller, 0x162au);
    esp_mesh_lookup_route(address, &status, route);

    uint32_t result = status != UINT8_MAX || route[1] != UINT16_MAX;

    mesh_mutex_unlock(mesh_conn_mutex, caller, 0x1631u);
    return result;
}
