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

/* Bind to the original shared storage. If it is local in the archive
 * member, expose that symbol when linking rather than defining a new slot. */
extern void *prb_client_lock;

/* The listing does not include the bytes of .LC8, .LC9, or .LC10.
 * The messages below are substitutes for those error-path literals. */
int prb_cli_deinit(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Private Beacon Client model is NULL");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Private Beacon Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Private Beacon Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        void *internal_data =
            bt_mesh_ext_model_get_user_data_internal_data(model);
        bt_mesh_ext_client_clear_list(internal_data);
        bt_mesh_ext_model_free_user_data_internal_data(model);
    }

    bt_mesh_ext_mutex_free(prb_client_lock);
    bt_mesh_ext_free(prb_client_lock);
    prb_client_lock = NULL;
    return 0;
}
