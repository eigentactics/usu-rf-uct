/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(void *model);
extern void bt_mesh_ext_client_clear_list(void *internal_data);
extern void bt_mesh_ext_model_free_user_data_internal_data(void *model);
extern void *bt_mesh_ext_model_get_user_data_vendor_data(void *model);
extern void bt_mesh_ext_model_free_user_data_vendor_data(void *model);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_mutex_free(void *lock);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

extern void *mbt_cli_lock;

int mbt_cli_deinit(void *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid BLOB Transfer Client model");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_ext_client_clear_list(bt_mesh_ext_model_get_user_data_internal_data(model));
        bt_mesh_ext_model_free_user_data_internal_data(model);
    }

    if (bt_mesh_ext_model_get_user_data_vendor_data(model) != NULL) {
        uint8_t *cli = (uint8_t *)bt_mesh_ext_model_get_user_data_vendor_data(model);
        for (uint32_t i = 0; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
            uint8_t *base = *(uint8_t **)(cli + 56);
            uint8_t *rx = base + i * 44u;
            if (rx != NULL) {
                bt_mesh_ext_free(*(void **)(rx + 8));
                bt_mesh_ext_free(*(void **)(rx + 16));
                memset(rx, 0, 44u);
            }
        }
        bt_mesh_ext_free(*(void **)(cli + 56));
        bt_mesh_ext_free(*(void **)(cli + 60));
        bt_mesh_ext_free(*(void **)(cli + 64));
        bt_mesh_ext_free(*(void **)(cli + 112));
        bt_mesh_ext_free(*(void **)(cli + 120));
        bt_mesh_ext_model_free_user_data_vendor_data(model);
    }

    bt_mesh_ext_mutex_free(mbt_cli_lock);
    bt_mesh_ext_free(mbt_cli_lock);
    mbt_cli_lock = NULL;
    return 0;
}
