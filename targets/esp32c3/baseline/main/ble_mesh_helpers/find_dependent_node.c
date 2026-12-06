/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern int bt_mesh_addr_in_uar(const void *uar, uint32_t addr);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void *find_dependent_node(uint8_t *entry, uint32_t addr, uint32_t type)
{
    if (!entry) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return (void *)0;
    }

    void **list = (void **)(entry + (type ? 28 : 40));
    bt_mesh_ext_mutex_lock(*(void **)(entry + 20));

    uint8_t *node = (uint8_t *)(*list);
    while (node) {
        if (bt_mesh_addr_in_uar(node + 4, addr)) {
            break;
        }
        node = *(uint8_t **)node;
    }

    bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
    return node;
}
