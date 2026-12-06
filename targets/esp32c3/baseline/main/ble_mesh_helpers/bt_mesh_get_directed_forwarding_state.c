/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_subnet_get(uint32_t net_idx);
extern void **bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

uint32_t bt_mesh_get_directed_forwarding_state(uint32_t net_idx)
{
    void *sub = bt_mesh_ext_subnet_get(net_idx);
    if (sub == 0) {
        bt_mesh_lib_log_error("Invalid netkey index(%d)", net_idx);
        return 234;
    }
    return ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[360 / 4])(sub);
}
