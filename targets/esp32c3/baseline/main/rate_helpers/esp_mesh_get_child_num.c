/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_conn_mutex;
extern uint8_t g_mesh_conn[712];

extern void mesh_mutex_lock(void *mutex, const char *function, int line);
extern void mesh_mutex_unlock(void *mutex, const char *function, int line);

typedef uint16_t mesh_halfword_t __attribute__((__may_alias__));

uint32_t esp_mesh_get_child_num(void)
{
    uint32_t count = 0;

    mesh_mutex_lock(mesh_conn_mutex, __func__, 0x1e3a);

    for (unsigned i = 0; i < 10; ++i) {
        const volatile mesh_halfword_t *flags =
            (const volatile mesh_halfword_t *)(g_mesh_conn + 64u * i + 6u);
        count += *flags & 1u;
    }

    mesh_mutex_unlock(mesh_conn_mutex, __func__, 0x1e40);

    return count;
}
