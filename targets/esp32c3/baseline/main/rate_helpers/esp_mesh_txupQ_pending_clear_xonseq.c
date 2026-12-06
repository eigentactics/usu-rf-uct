/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_conn_mutex;
extern uint8_t g_mesh_conn[712];

extern void mesh_mutex_lock(void *mutex, const char *caller, int line);
extern void mesh_mutex_unlock(void *mutex, const char *caller, int line);
extern uint32_t esp_mesh_get_child_idx(uint32_t child);

typedef uint32_t mesh_word_t __attribute__((__may_alias__));

uint32_t esp_mesh_txupQ_pending_clear_xonseq(uint32_t child)
{
    static const char caller[] = "esp_mesh_txupQ_pending_clear_xonseq";

    mesh_mutex_lock(mesh_conn_mutex, caller, 1492);

    uint32_t index = esp_mesh_get_child_idx(child);
    if (index != UINT32_MAX) {
        uint32_t offset = (index << 6) + 8u;
        *(volatile mesh_word_t *)(g_mesh_conn + offset) = 0;
    }

    mesh_mutex_unlock(mesh_conn_mutex, caller, 1497);
    return 0;
}
