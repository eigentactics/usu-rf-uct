/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t (*ptr_u32_fn)(void *);
typedef uint32_t (*lpn_grp_fn)(void *, uint8_t);

extern const uint32_t *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern int bt_mesh_dst_in_forwarding_table_entry(void *sub, uint32_t dst);
extern int bt_mesh_start_directed_forwarding_solic(void *sub, uint16_t *addrs, uint32_t count);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

static inline void *slot_fn(uint32_t offset)
{
    return (void *)(uintptr_t)bt_mesh_ext_funcs_get()[offset / 4];
}

static inline uint32_t lpn_group_get(void *lpn, uint8_t idx)
{
    return ((lpn_grp_fn)slot_fn(244))(lpn, idx);
}

int bt_mesh_directed_friend_solicitation(void *lpn, void *sub)
{
    if (!lpn || !sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (((ptr_u32_fn)slot_fn(392))(sub) != 1U) {
        bt_mesh_lib_log_warn("Directed friend is disabled in subnet 0x%04x", bt_mesh_ext_sub_get_net_idx(sub));
        return 0;
    }

    uint16_t *addrs = (uint16_t *)bt_mesh_ext_calloc(((ptr_u32_fn)slot_fn(240))(lpn));
    if (!addrs) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    uint32_t cnt = 0;
    for (uint32_t i = 0; i < ((ptr_u32_fn)slot_fn(236))(lpn); i++) {
        uint8_t idx = (uint8_t)i;
        if (lpn_group_get(lpn, idx) >= 0xc000U && lpn_group_get(lpn, idx) <= 0xfeffU) {
            goto add_addr;
        }
        if ((int16_t)lpn_group_get(lpn, idx) < 0) {
            if (lpn_group_get(lpn, idx) < 0xc000U) {
                goto add_addr;
            }
        }
        if (lpn_group_get(lpn, idx) <= 0xfffaU) {
            continue;
        }
        if (lpn_group_get(lpn, idx) == 0xffffU) {
            if (lpn_group_get(lpn, idx) != 0xffffU) {
                continue;
            }
        }
        if (lpn_group_get(lpn, idx) == 0xfffbU) {
            continue;
        }
        if (lpn_group_get(lpn, idx) == 0xffffU) {
            continue;
        }
        if (lpn_group_get(lpn, idx) == 0xfffeU) {
            continue;
        }
add_addr:
        {
            uint32_t addr = lpn_group_get(lpn, idx);
            if (!bt_mesh_dst_in_forwarding_table_entry(sub, addr)) {
                addrs[cnt++] = (uint16_t)lpn_group_get(lpn, idx);
            }
        }
    }

    int err = 0;
    if (cnt != 0) {
        err = bt_mesh_start_directed_forwarding_solic(sub, addrs, cnt);
        if (err != 0) {
            bt_mesh_lib_log_error("Directed friend failed to start solicitation");
        }
    }

    bt_mesh_ext_free(addrs);
    return err;
}
