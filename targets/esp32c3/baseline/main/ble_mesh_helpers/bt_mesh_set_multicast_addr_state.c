/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t bt_mesh_ext_model_get_id(void *model);
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_model_get_user_data_vendor_data(void *model);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_set_multicast_addr_state(void *model, uint16_t addr)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid BLOB Transfer Client model");
        return -22;
    }

    if (bt_mesh_ext_model_get_id(model) != 0x1401u) {
        bt_mesh_lib_log_error("Invalid BLOB Transfer Client model");
        return -22;
    }

    if ((int16_t)addr >= 0) {
        bt_mesh_lib_log_error("Invalid multicast addr 0x%04x", addr);
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return -22;
    }

    uint8_t *cli = (uint8_t *)bt_mesh_ext_model_get_user_data_vendor_data(model);
    if (cli == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return -22;
    }

    *(uint16_t *)(cli + 68) = addr;
    cli[74] |= 0x04u;
    return 0;
}
