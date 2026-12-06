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

int bt_mesh_set_transfer_ttl_state(void *model, uint8_t ttl)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid BLOB Transfer Client model");
        return -22;
    }

    if (bt_mesh_ext_model_get_id(model) != 0x1401u) {
        bt_mesh_lib_log_error("Invalid BLOB Transfer Client model");
        return -22;
    }

    if (((uint32_t)ttl ^ 128u) < 127u || (uint32_t)ttl == 1u) {
        bt_mesh_lib_log_error("Invalid transfer TTL 0x%02x", ttl);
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

    cli[52] = ttl;
    cli[74] |= 0x01u;
    return 0;
}
