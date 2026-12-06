/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void *(*sub_ptr_fn)(void *);

extern const uint32_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern int forwarding_table_entry_path_match(void *entry, uint32_t orig, uint32_t dst);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

static inline void *slot_fn(uint32_t offset)
{
    return (void *)(uintptr_t)bt_mesh_ext_funcs_get()[offset / 4];
}

void *bt_mesh_find_forwarding_table_entry(void *sub, uint32_t orig, uint32_t dst,
                                          uint32_t allow_dep, uint32_t fixed_path,
                                          uint8_t *out_fixed)
{
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return (void *)0;
    }

    bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(sub));
    uint8_t *entry = *(uint8_t **)((sub_ptr_fn)slot_fn(540))(sub);

    uint32_t check_fwd = allow_dep | (fixed_path ^ 1U);
    uint32_t check_rev = allow_dep | fixed_path;

    while (entry) {
        if (check_fwd && forwarding_table_entry_path_match(entry, orig, dst)) {
            bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));
            if (out_fixed) {
                *out_fixed = 1;
            }
            return entry;
        }
        if (check_rev && (entry[16] & 2U) && forwarding_table_entry_path_match(entry, dst, orig)) {
            bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));
            if (out_fixed) {
                *out_fixed = 0;
            }
            return entry;
        }
        entry = *(uint8_t **)entry;
    }

    bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));
    return (void *)0;
}
