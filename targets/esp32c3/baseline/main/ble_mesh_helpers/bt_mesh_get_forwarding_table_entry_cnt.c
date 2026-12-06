/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef void *(*sub_ptr_fn)(void *);

extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

static void *load_fn(uint32_t offset)
{
    void *fn;
    memcpy(&fn, bt_mesh_ext_funcs_get() + offset, sizeof(fn));
    return fn;
}

uint16_t bt_mesh_get_forwarding_table_entry_cnt(void *sub, uint32_t fixed_path)
{
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return 0;
    }

    sub_ptr_fn get_mutex = (sub_ptr_fn)load_fn(536);
    bt_mesh_ext_r_mutex_lock(get_mutex(sub));

    sub_ptr_fn get_list = (sub_ptr_fn)load_fn(540);
    uint8_t *entry = *(uint8_t **)get_list(sub);
    uint16_t cnt = 0;

    while (entry) {
        if ((*(uint32_t *)(entry + 16) & 1U) == fixed_path) {
            cnt++;
        }
        entry = *(uint8_t **)entry;
    }

    get_mutex = (sub_ptr_fn)load_fn(536);
    bt_mesh_ext_r_mutex_unlock(get_mutex(sub));
    bt_mesh_lib_log_info("FwEntryCnt:%d", cnt);
    return cnt;
}
