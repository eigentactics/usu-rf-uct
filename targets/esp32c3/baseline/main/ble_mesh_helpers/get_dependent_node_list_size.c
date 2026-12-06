/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

uint16_t get_dependent_node_list_size(void *entry, int is_orig)
{
    uint8_t *e = (uint8_t *)entry;
    if (!e) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return 0;
    }

    void **list = (void **)(e + (is_orig ? 28 : 40));
    void *mutex = *(void **)(e + 20);
    bt_mesh_ext_mutex_lock(mutex);

    uint16_t size = 0;
    void *node = *list;
    while (node != NULL) {
        node = *(void **)node;
        size++;
    }

    bt_mesh_ext_mutex_unlock(*(void **)(e + 20));
    bt_mesh_lib_log_debug("Fw:%p:DepCnt:%d:Ori:%d", entry, size, is_orig);
    return size;
}
