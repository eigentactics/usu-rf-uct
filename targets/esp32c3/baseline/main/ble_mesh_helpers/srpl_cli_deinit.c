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
    const struct bt_mesh_model *model);
extern void bt_mesh_ext_mutex_free(void *lock);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *format, ...);

extern void *srpl_client_lock;

/*
 * The disassembly identifies .LC2, .LC3, and .LC4 but does not include
 * their bytes. Override these fallback strings with the original literals
 * if exact diagnostic output is required.
 */
#ifndef SRPL_CLI_DEINIT_LC2
#define SRPL_CLI_DEINIT_LC2 "SRPL client model is null"
#endif
#ifndef SRPL_CLI_DEINIT_LC3
#define SRPL_CLI_DEINIT_LC3 "SRPL client model is not in the primary element"
#endif
#ifndef SRPL_CLI_DEINIT_LC4
#define SRPL_CLI_DEINIT_LC4 "SRPL client model has no user data"
#endif

int srpl_cli_deinit(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Solicitation PDU RPL Client model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Solicitation PDU RPL Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Solicitation PDU RPL Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_ext_client_clear_list(
            bt_mesh_ext_model_get_user_data_internal_data(model));
        bt_mesh_ext_model_free_user_data_internal_data(model);
    }

    bt_mesh_ext_mutex_free(srpl_client_lock);
    bt_mesh_ext_free(srpl_client_lock);
    srpl_client_lock = NULL;

    return 0;
}
