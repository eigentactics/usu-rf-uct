/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct fsm_slist {
    void *head;
    void *tail;
};

extern void *fsm_mutex;
extern struct fsm_slist fsm_list;

extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void *find_path_origin_fsm(void *sub, uint32_t dst)
{
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return (void *)0;
    }

    bt_mesh_ext_r_mutex_lock(fsm_mutex);
    uint8_t *fsm = (uint8_t *)fsm_list.head;
    while (fsm) {
        uint16_t fsm_dst = *(uint16_t *)(fsm + 30);
        if (fsm_dst != 0 && fsm_dst == dst && *(void **)(fsm + 12) == sub) {
            bt_mesh_ext_r_mutex_unlock(fsm_mutex);
            return fsm;
        }
        fsm = *(uint8_t **)fsm;
    }

    bt_mesh_ext_r_mutex_unlock(fsm_mutex);
    return (void *)0;
}
