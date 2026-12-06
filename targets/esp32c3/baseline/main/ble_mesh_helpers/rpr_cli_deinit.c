/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

struct bt_mesh_model;

extern void *rpr_client_lock;
extern void *bt_mesh_ext_model_get_user_data(struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(
    struct bt_mesh_model *model);
extern void bt_mesh_ext_model_free_user_data_internal_data(
    struct bt_mesh_model *model);
extern void bt_mesh_ext_client_clear_list(void *internal_data);
extern void bt_mesh_ext_mutex_free(void *lock);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *format, ...);

int rpr_cli_deinit(struct bt_mesh_model *model)
{
    /* The listing omits the contents of .LC20 and .LC21. The diagnostics
       below are substitutes used only on the two invalid-input paths. */
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Remote Provisioning Client model");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Remote Provisioning Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_ext_client_clear_list(
            bt_mesh_ext_model_get_user_data_internal_data(model));
        bt_mesh_ext_model_free_user_data_internal_data(model);
    }

    bt_mesh_ext_mutex_free(rpr_client_lock);
    bt_mesh_ext_free(rpr_client_lock);
    rpr_client_lock = NULL;

    return 0;
}
