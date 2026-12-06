/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t (*sub_u32_fn)(void *);

extern const uint32_t *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_model_get_groups_size(void *model);
extern uint32_t bt_mesh_ext_model_get_groups_count(void *model);
extern uint32_t bt_mesh_ext_model_get_group(void *model, uint8_t idx);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern int bt_mesh_dst_in_forwarding_table_entry(void *sub, uint32_t dst);
extern int bt_mesh_start_directed_forwarding_solic(void *sub, uint16_t *addrs, uint32_t count);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

static inline void *slot_fn(uint32_t offset)
{
    return (void *)(uintptr_t)bt_mesh_ext_funcs_get()[offset / 4];
}

int bt_mesh_directed_forwarding_node_solicitation(void *model, void *sub)
{
    if (!model || !sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (((sub_u32_fn)slot_fn(360))(sub) != 1U) {
        bt_mesh_lib_log_info("Directed forwarding solicitation needs directed forwarding enable");
        return 0;
    }

    uint16_t *addrs = (uint16_t *)bt_mesh_ext_calloc(bt_mesh_ext_model_get_groups_size(model));
    if (!addrs) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_lib_log_info("DFSoli:SNID:%d", bt_mesh_ext_sub_get_net_idx(sub));

    uint32_t cnt = 0;
    for (uint32_t i = 0; i < bt_mesh_ext_model_get_groups_count(model); i++) {
        uint32_t addr = bt_mesh_ext_model_get_group(model, (uint8_t)i);
        if ((uint16_t)(addr + 0x8000U) < 0x7f00U || (uint16_t)(addr + 4U) < 2U) {
            if (!bt_mesh_dst_in_forwarding_table_entry(sub, addr)) {
                addrs[cnt++] = (uint16_t)addr;
                bt_mesh_lib_log_info("SoliAddr:%04x:ToFDT", addr);
            }
        }
    }

    int err = 0;
    if (cnt != 0) {
        err = bt_mesh_start_directed_forwarding_solic(sub, addrs, cnt);
        if (err != 0) {
            bt_mesh_lib_log_error("Directed forwarding node failed to start solicitation");
        }
    }

    bt_mesh_ext_free(addrs);
    return err;
}
