/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void bt_mesh_ext_model_set_key(struct bt_mesh_model *model,
                                      uint16_t index, uint16_t key);
extern void bt_mesh_lib_log_error(const char *format, ...);

int lcd_srv_init(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Large Comp Data Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Large Comp Data Server only allowed in primary element");
        return -22;
    }

    uint32_t config_word;
    memcpy(&config_word, bt_mesh_ext_config_get(), sizeof config_word);
    if ((config_word & UINT32_C(0x08000000)) == 0) {
        bt_mesh_lib_log_error("Models Metadata Page 0 not enabled!");
        return -22;
    }

    void *user_data = bt_mesh_ext_model_get_user_data(model);
    if (user_data == NULL) {
        bt_mesh_lib_log_error("No Large Comp Data Server context provided");
        return -22;
    }

    bt_mesh_ext_model_set_key(model, 0, UINT16_C(0xfffe));
    memcpy(user_data, &model, sizeof model);
    return 0;
}
