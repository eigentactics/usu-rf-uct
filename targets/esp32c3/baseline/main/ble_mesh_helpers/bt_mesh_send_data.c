/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_model_get_user_data_vendor_data(void *model);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern bool is_busy(void *cli, uint32_t proc);
extern int chunk_transfer(void *cli);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

int bt_mesh_send_data(void *input_ptr)
{
    const uint8_t *in = (const uint8_t *)input_ptr;
    if (in == NULL || *(void * const *)in == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    void *model = *(void * const *)in;
    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return -22;
    }

    uint8_t *cli = (uint8_t *)bt_mesh_ext_model_get_user_data_vendor_data(model);
    if (cli == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return -22;
    }

    if (is_busy(cli, 3u)) {
        return -16;
    }

    uint32_t i;
    for (i = 0u; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
        if ((*(void * const * const *)(cli + 60))[i] != NULL) {
            cli[94] = in[4];
            cli[100] = in[10];
            *(uint16_t *)(cli + 98) = *(const uint16_t *)(in + 8);
            *(uint16_t *)(cli + 96) = *(const uint16_t *)(in + 6);
            return chunk_transfer(cli);
        }
    }

    bt_mesh_lib_log_warn("No Active BLOB Receivers for sending data");
    return -19;
}
