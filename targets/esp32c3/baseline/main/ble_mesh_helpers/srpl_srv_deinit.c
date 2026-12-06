/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly identifies .LC3, .LC4, and .LC5 but does not show their
 * contents. For exact logging behavior, supply these three arrays at link
 * time with the corresponding NUL-terminated strings from srpl_srv.c.o.
 */

int srpl_srv_deinit(struct bt_mesh_model *model)
{
    if (!model) {
        bt_mesh_lib_log_error("Invalid Solicitation PDU RPL Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Solicitation PDU RPL Server only allowed in primary element");
        return -22;
    }

    if (!bt_mesh_ext_model_get_user_data(model)) {
        bt_mesh_lib_log_error("No Solicitation PDU RPL Server context provided");
        return -22;
    }

    return 0;
}
