/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern const char *bt_hex(const void *buf, size_t len);

int cache_rpr_report(void *srv_arg, void *buf, uint32_t outbound)
{
    uint8_t *srv = (uint8_t *)srv_arg;
    uint8_t *node = (uint8_t *)bt_mesh_ext_calloc(12);
    if (node == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_lib_log_info("Itm:%p:CacheRrpSrvMsg:%s", node, bt_hex(*(void **)buf, *(uint16_t *)((uint8_t *)buf + 4)));
    bt_mesh_ext_mutex_lock(*(void **)(srv + 124));

    *(void **)(node + 0) = NULL;
    *(uint8_t *)(node + 4) = (uint8_t)outbound;
    *(void **)(node + 8) = buf;

    void **head = (void **)(srv + 112);
    void **tail = (void **)(srv + 116);
    if (*tail != NULL) {
        *(void **)(*tail) = node;
        *tail = node;
    } else {
        *tail = node;
        *head = node;
    }

    bt_mesh_ext_mutex_unlock(*(void **)(srv + 124));
    return 0;
}
