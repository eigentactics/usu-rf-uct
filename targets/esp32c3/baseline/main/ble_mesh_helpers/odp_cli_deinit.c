/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(
    struct bt_mesh_model *model);
extern void bt_mesh_ext_client_clear_list(void *internal_data);
extern void bt_mesh_ext_model_free_user_data_internal_data(
    struct bt_mesh_model *model);
extern void bt_mesh_ext_mutex_free(void *lock);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *format, ...);

/* This must resolve to the original lock storage, not a new variable. */
extern void *odp_client_lock;

/*
 * The listing gives the relocation targets but not their string bytes.
 * Supply these symbols with the original contents of .LC2, .LC3, and .LC4,
 * respectively, to preserve the error-path log arguments.
 */

int odp_cli_deinit(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid On-Demand Private Proxy Client model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("On-Demand Private Proxy Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No On-Demand Private Proxy Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_ext_client_clear_list(
            bt_mesh_ext_model_get_user_data_internal_data(model));
        bt_mesh_ext_model_free_user_data_internal_data(model);
    }

    bt_mesh_ext_mutex_free(odp_client_lock);
    bt_mesh_ext_free(odp_client_lock);
    odp_client_lock = NULL;

    return 0;
}
