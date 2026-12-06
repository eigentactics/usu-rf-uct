/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_ext_free(void *ptr);

void abort_rpr_srv_pdu_transfer(void *srv)
{
    uint8_t *s = (uint8_t *)srv;

    bt_mesh_lib_log_info("AbortRprPduTrans");
    bt_mesh_ext_mutex_lock(*(void **)(s + 124));

    void **head = (void **)(s + 112);
    void **tail = (void **)(s + 116);
    while (*head != NULL) {
        uint8_t *node = (uint8_t *)(*head);
        void *next = *(void **)node;
        *head = next;
        if (*tail == node) {
            *tail = next;
        }
        bt_mesh_ext_free_buf(*(void **)(node + 8));
        bt_mesh_ext_free(node);
    }

    bt_mesh_ext_mutex_unlock(*(void **)(s + 124));
}
