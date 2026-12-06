/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef void *(*sub_ptr_fn)(void *);

extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern uint32_t bt_mesh_ext_primary_addr(void);
extern void remove_forwarding_table_entry(void *entry);
extern void path_origin_fsm_loop(void *fsm, uint32_t event);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

static void *load_fn(uint32_t offset)
{
    void *fn;
    memcpy(&fn, bt_mesh_ext_funcs_get() + offset, sizeof(fn));
    return fn;
}

void bt_mesh_remove_forwarding_table_entry(void *sub, uint32_t fixed_path)
{
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return;
    }

    uint32_t net_idx = bt_mesh_ext_sub_get_net_idx(sub);
    bt_mesh_lib_log_info("RmSNID:%d:FdtFixed:%d", net_idx, fixed_path);

    sub_ptr_fn get_mutex = (sub_ptr_fn)load_fn(536);
    bt_mesh_ext_r_mutex_lock(get_mutex(sub));

    sub_ptr_fn get_list = (sub_ptr_fn)load_fn(540);
    uint8_t *entry = *(uint8_t **)get_list(sub);
    while (entry) {
        uint8_t *next = *(uint8_t **)entry;
        if ((*(uint32_t *)(entry + 16) & 1U) == fixed_path) {
            void *fsm = *(void **)(entry + 12);
            uint16_t orig = *(uint16_t *)(entry + 24);
            remove_forwarding_table_entry(entry);
            if (bt_mesh_ext_primary_addr() == orig && fixed_path == 0) {
                path_origin_fsm_loop(fsm, 8);
            }
        }
        entry = next;
    }

    get_mutex = (sub_ptr_fn)load_fn(536);
    bt_mesh_ext_r_mutex_unlock(get_mutex(sub));
}
