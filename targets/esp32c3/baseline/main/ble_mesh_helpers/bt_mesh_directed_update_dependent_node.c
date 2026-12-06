/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void *(*sub_ptr_fn)(void *);

extern uint32_t bt_mesh_ext_primary_addr(void);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern const uint32_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern int find_and_add_dependent_node(void *entry, uint32_t addr, uint32_t len, uint32_t type, uint8_t *dep_added);
extern int find_and_remove_dependent_node(void *entry, uint32_t addr, uint32_t type);
extern int send_dep_node_update(void *sub, void *info);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

static inline void *slot_fn(uint32_t offset)
{
    return (void *)(uintptr_t)bt_mesh_ext_funcs_get()[offset / 4];
}

int bt_mesh_directed_update_dependent_node(void *sub, uint32_t add, uint32_t addr, uint32_t elem_cnt)
{
    uint32_t primary = bt_mesh_ext_primary_addr();
    uint8_t dep_updated = 0;

    if (!sub || add >= 2U || (int16_t)addr <= 0 || elem_cnt == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    bt_mesh_lib_log_info("Subnet %d DepNode Update, type %d, addr %04x, elm_num %d", bt_mesh_ext_sub_get_net_idx(sub), add, addr, elem_cnt);

    bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(sub));
    uint8_t *entry = *(uint8_t **)((sub_ptr_fn)slot_fn(540))(sub);
    if (!entry) {
        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));
        bt_mesh_lib_log_warn("No matching forwarding table entry found");
        return 0;
    }

    uint8_t len_m1 = (uint8_t)(elem_cnt - 1U);
    int send_needed = 0;
    while (entry) {
        uint8_t flags = entry[16];
        if (!(flags & 1U)) {
            if (*(uint16_t *)(entry + 24) == primary) {
                if (add != 0) {
                    send_needed = find_and_add_dependent_node(entry, addr, len_m1, 1, &dep_updated);
                } else {
                    send_needed = find_and_remove_dependent_node(entry, addr, 1);
                }
            } else if (*(uint16_t *)(entry + 36) == primary) {
                if (add == 0) {
                    send_needed = find_and_remove_dependent_node(entry, addr, 0);
                } else if (flags & 2U) {
                    send_needed = find_and_add_dependent_node(entry, addr, (uint8_t)(elem_cnt - 1U), 0, &dep_updated);
                } else {
                    send_needed = 0;
                }
            } else {
                send_needed = 0;
            }
        }
        entry = *(uint8_t **)entry;
    }

    bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));
    if (send_needed == 0 && dep_updated == 0) {
        bt_mesh_lib_log_warn("No matching forwarding table entry found");
        return 0;
    }

    uint8_t info[8] = {0};
    info[0] = (uint8_t)(add & 1U);
    *(uint16_t *)(info + 2) = (uint16_t)primary;
    *(uint16_t *)(info + 4) = (uint16_t)(((elem_cnt != 1U) ? 1U : 0U) | (addr << 1));
    info[6] = (uint8_t)elem_cnt;

    int err = send_dep_node_update(sub, info);
    if (err != 0) {
        bt_mesh_lib_log_error("Dependent update, failed to send Dependent Node Update");
    }
    return err;
}
