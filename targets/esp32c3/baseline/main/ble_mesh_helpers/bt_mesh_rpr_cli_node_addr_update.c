/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *bt_mesh_ext_prov_link_get_pb_remote_data(void *link);
extern const uintptr_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void bt_mesh_rpr_cli_node_addr_update(void *link)
{
    uint8_t *data = (uint8_t *)bt_mesh_ext_prov_link_get_pb_remote_data(link);
    if (data == NULL) {
        bt_mesh_lib_log_error("No PB-Remote client data provided");
        return;
    }

    uint16_t (*fn)(void *) = (uint16_t (*)(void *))bt_mesh_ext_funcs_get()[100 / 4];
    uint16_t addr = fn(link);
    *(uint16_t *)(data + 10) = addr;
}
