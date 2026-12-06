/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern int bt_mesh_addr_in_uar(const void *uar, uint32_t addr);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

int find_and_remove_dependent_node(uint8_t *entry, uint32_t addr, uint32_t type)
{
    if (!entry) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return 0;
    }

    uint8_t **list = (uint8_t **)(entry + (type ? 28 : 40));
    bt_mesh_ext_mutex_lock(*(void **)(entry + 20));

    uint8_t *cur = list[0];
    uint8_t *prev = (uint8_t *)0;
    while (cur) {
        uint8_t *next = *(uint8_t **)cur;
        int found = bt_mesh_addr_in_uar(cur + 4, addr);
        if (found) {
            uint8_t *tail = list[1];
            if (!prev) {
                list[0] = next;
                if (cur == tail) {
                    list[1] = next;
                }
            } else {
                *(uint8_t **)prev = next;
                if (cur == tail) {
                    list[1] = prev;
                }
            }
            *(void **)cur = (void *)0;
            bt_mesh_ext_free(cur);
            bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
            bt_mesh_lib_log_info("AddrDepN:%04x:RmOri:%d", addr, type);
            return found;
        }
        prev = cur;
        cur = next;
    }

    bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
    bt_mesh_lib_log_info("UnFndAddrDepN:%04x:RmOri:%d", addr, type);
    return 0;
}
