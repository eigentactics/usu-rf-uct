/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void bt_mesh_ext_mutex_free(void *lock);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *format, ...);

/* Bind these names to the original storage, not to independent copies. */
extern void *volatile brc_server_lock;
extern void *volatile brc_srv;

/*
 * The disassembly identifies the log strings by relocation but does not
 * include their bytes. The integration must supply these arrays with the
 * original NUL-terminated contents of .LC11, .LC12, and .LC13, respectively.
 */

int brc_srv_deinit(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Bridge Configuration Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Bridge Configuration Server only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Bridge Configuration Server context provided");
        return -22;
    }

    void *lock = brc_server_lock;
    brc_srv = NULL;
    bt_mesh_ext_mutex_free(lock);
    bt_mesh_ext_free(brc_server_lock);
    brc_server_lock = NULL;

    return 0;
}
