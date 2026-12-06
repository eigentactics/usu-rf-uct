/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_conn_mutex;
extern void mesh_mutex_lock(void *mutex, const char *caller, int line);
extern void mesh_mutex_unlock(void *mutex, const char *caller, int line);
extern uint32_t esp_mesh_get_child_idx(uint32_t child);

uint32_t esp_mesh_get_child_idx_lock(uint32_t child)
{
    mesh_mutex_lock(mesh_conn_mutex, __func__, 0x1e7e);
    uint32_t idx = esp_mesh_get_child_idx(child);
    mesh_mutex_unlock(mesh_conn_mutex, __func__, 0x1e80);
    return idx;
}
