/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(
    const struct bt_mesh_model *model);
extern void bt_mesh_ext_client_clear_list(void *internal_data);
extern void bt_mesh_ext_model_free_user_data_internal_data(
    struct bt_mesh_model *model);
extern void bt_mesh_ext_mutex_free(void *lock);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * Bind this symbol to the existing lock slot shared with initialization.
 * If the slot is local in the original object, expose it when integrating
 * this replacement; do not allocate a second slot.
 */
extern void *brc_client_lock;

/*
 * The disassembly does not include the bytes of .LC9, .LC10, or .LC11.
 * To preserve the error calls exactly, provide these bindings to the
 * corresponding original strings.
 */

int brc_cli_deinit(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Bridge Configuration Client model is NULL");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Bridge Configuration Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Bridge Configuration Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_ext_client_clear_list(
            bt_mesh_ext_model_get_user_data_internal_data(model));
        bt_mesh_ext_model_free_user_data_internal_data(model);
    }

    bt_mesh_ext_mutex_free(brc_client_lock);
    bt_mesh_ext_free(brc_client_lock);
    brc_client_lock = NULL;
    return 0;
}
