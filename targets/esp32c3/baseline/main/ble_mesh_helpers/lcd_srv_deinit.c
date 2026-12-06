/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(struct bt_mesh_model *model);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly identifies .LC0, .LC1, and .LC2 but does not show
 * their contents. Supply these arrays with the corresponding original
 * NUL-terminated strings to preserve the error-path log arguments.
 */

int lcd_srv_deinit(struct bt_mesh_model *model)
{
    if (!model) {
        bt_mesh_lib_log_error("Invalid Large Comp Data Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Large Comp Data Server only allowed in primary element");
        return -22;
    }

    if (!bt_mesh_ext_model_get_user_data(model)) {
        bt_mesh_lib_log_error("No Large Comp Data Server context provided");
        return -22;
    }

    return 0;
}
