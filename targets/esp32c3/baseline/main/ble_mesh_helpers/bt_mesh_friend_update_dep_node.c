/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef uint32_t (*void_u32_fn)(void);
typedef void *(*u8_ptr_fn)(uint8_t);
typedef uint32_t (*ptr_u32_fn)(void *);

extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern int bt_mesh_directed_update_dependent_node(void *sub, uint32_t add, uint32_t addr, uint32_t elem_cnt);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

static void *load_fn(uint32_t offset)
{
    void *fn;
    memcpy(&fn, bt_mesh_ext_funcs_get() + offset, sizeof(fn));
    return fn;
}

int bt_mesh_friend_update_dep_node(void *sub, uint32_t add)
{
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint32_t i = 0;
    while (1) {
        void_u32_fn get_cnt = (void_u32_fn)load_fn(248);
        if (i >= get_cnt()) {
            break;
        }

        u8_ptr_fn get_lpn = (u8_ptr_fn)load_fn(252);
        void *lpn = get_lpn((uint8_t)i);

        ptr_u32_fn fn224 = (ptr_u32_fn)load_fn(224);
        if (!fn224(lpn)) {
            i++;
            continue;
        }

        ptr_u32_fn fn228 = (ptr_u32_fn)load_fn(228);
        if (!fn228(lpn)) {
            i++;
            continue;
        }

        ptr_u32_fn fn232 = (ptr_u32_fn)load_fn(232);
        uint32_t lpn_net_idx = fn232(lpn);
        if (lpn_net_idx != bt_mesh_ext_sub_get_net_idx(sub)) {
            i++;
            continue;
        }

        ptr_u32_fn get_addr = (ptr_u32_fn)load_fn(216);
        if (get_addr(lpn) == 0) {
            i++;
            continue;
        }

        get_addr = (ptr_u32_fn)load_fn(216);
        if ((int16_t)get_addr(lpn) < 0) {
            i++;
            continue;
        }

        get_addr = (ptr_u32_fn)load_fn(216);
        uint32_t addr = get_addr(lpn);
        ptr_u32_fn get_elem = (ptr_u32_fn)load_fn(220);
        uint32_t elem_cnt = get_elem(lpn);

        if (bt_mesh_directed_update_dependent_node(sub, add, addr, elem_cnt) != 0) {
            bt_mesh_lib_log_error("Friend failed to update dependent node");
        }
        i++;
    }

    return 0;
}
