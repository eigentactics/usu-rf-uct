/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(struct bt_mesh_model *model);
extern void bt_mesh_ext_model_free_user_data_internal_data(struct bt_mesh_model *model);
extern void bt_mesh_ext_client_clear_list(void *internal_data);
extern void bt_mesh_ext_mutex_free(void *mutex);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void *lcd_client_lock;

/*
 * The disassembly identifies the error strings by relocation but does not
 * show their bytes. Supply the original .LC2, .LC3, and .LC4 contents at
 * link time under these names to preserve the log arguments exactly.
 */

int lcd_cli_deinit(struct bt_mesh_model *model)
{
    if (model == 0) {
        bt_mesh_lib_log_error("Invalid Large Comp Data Client model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Large Comp Data Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == 0) {
        bt_mesh_lib_log_error("No Large Comp Data Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != 0) {
        bt_mesh_ext_client_clear_list(
            bt_mesh_ext_model_get_user_data_internal_data(model));
        bt_mesh_ext_model_free_user_data_internal_data(model);
    }

    bt_mesh_ext_mutex_free(lcd_client_lock);
    bt_mesh_ext_free(lcd_client_lock);
    lcd_client_lock = 0;

    return 0;
}
