/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

typedef void *(*sub_ptr_fn)(void *);

extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

static void *load_fn(uint32_t offset)
{
    void *fn;
    memcpy(&fn, bt_mesh_ext_funcs_get() + offset, sizeof(fn));
    return fn;
}

bool bt_mesh_dst_in_forwarding_table_entry(void *sub, uint32_t dst)
{
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return false;
    }

    sub_ptr_fn get_mutex = (sub_ptr_fn)load_fn(536);
    bt_mesh_ext_r_mutex_lock(get_mutex(sub));

    sub_ptr_fn get_list = (sub_ptr_fn)load_fn(540);
    uint8_t **list = (uint8_t **)get_list(sub);
    uint8_t *entry = *list;
    while (entry) {
        if (*(uint16_t *)(entry + 36) == dst) {
            get_mutex = (sub_ptr_fn)load_fn(536);
            bt_mesh_ext_r_mutex_unlock(get_mutex(sub));
            bt_mesh_lib_log_debug("FndDst:%04x:Fw:%p", dst, entry);
            return true;
        }
        entry = *(uint8_t **)entry;
    }

    get_mutex = (sub_ptr_fn)load_fn(536);
    bt_mesh_ext_r_mutex_unlock(get_mutex(sub));
    return false;
}
