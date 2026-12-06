/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_subnet_get(uint32_t net_idx);
extern void *find_path_origin_fsm(void *sub, uint32_t dst);
extern void path_origin_fsm_loop(void *fsm, uint32_t event);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_start_path_monitor_test(uint32_t net_idx, uint32_t dst)
{
    if (net_idx >= 0x1000U) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", net_idx);
        return -22;
    }

    if (dst == 0 || dst == 0xfffbU) {
        bt_mesh_lib_log_error("Invalid dst 0x%04x", dst);
        return -22;
    }

    void *sub = bt_mesh_ext_subnet_get(net_idx);
    if (!sub) {
        bt_mesh_lib_log_error("Subnet 0x%04x not found", net_idx);
        return -19;
    }

    void *fsm = find_path_origin_fsm(sub, dst);
    if (!fsm) {
        bt_mesh_lib_log_error("Path origin fsm not found, dst 0x%04x", dst);
        return -19;
    }

    path_origin_fsm_loop(fsm, 10);
    return 0;
}
