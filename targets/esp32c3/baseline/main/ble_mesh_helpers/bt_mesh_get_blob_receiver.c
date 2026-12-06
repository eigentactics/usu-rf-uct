/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_model_get_user_data_vendor_data(void *model);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void *bt_mesh_get_blob_receiver(void *model, uint16_t addr)
{
    if (model == NULL || (int16_t)addr <= 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return NULL;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return NULL;
    }

    const uint8_t *cli = (const uint8_t *)bt_mesh_ext_model_get_user_data_vendor_data(model);
    if (cli == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return NULL;
    }

    for (uint32_t i = 0; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
        uint8_t *rx = *(uint8_t * const *)(cli + 56) + i * 44u;
        if (*(const uint16_t *)rx == addr) {
            return rx;
        }
    }

    return NULL;
}
