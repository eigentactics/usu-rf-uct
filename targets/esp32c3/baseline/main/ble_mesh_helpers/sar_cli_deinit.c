/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void *sar_client_lock;

extern int bt_mesh_ext_model_in_primary(const void *model);
extern void *bt_mesh_ext_model_get_user_data(const void *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(const void *model);
extern void bt_mesh_ext_client_clear_list(void *internal_data);
extern void bt_mesh_ext_model_free_user_data_internal_data(void *model);
extern void bt_mesh_ext_mutex_free(void *lock);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly identifies .LC4, .LC5, and .LC6 but does not
 * include their contents. Supply the original NUL-terminated
 * strings under these names to reproduce the error-path logs.
 */

int sar_cli_deinit(void *model)
{
    if (!model) {
        bt_mesh_lib_log_error("Invalid SAR Config Client model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("SAR Config Client only allowed in primary element");
        return -22;
    }

    if (!bt_mesh_ext_model_get_user_data(model)) {
        bt_mesh_lib_log_error("No SAR Config Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model)) {
        bt_mesh_ext_client_clear_list(
            bt_mesh_ext_model_get_user_data_internal_data(model));
        bt_mesh_ext_model_free_user_data_internal_data(model);
    }

    bt_mesh_ext_mutex_free(sar_client_lock);
    bt_mesh_ext_free(sar_client_lock);
    sar_client_lock = 0;
    return 0;
}
