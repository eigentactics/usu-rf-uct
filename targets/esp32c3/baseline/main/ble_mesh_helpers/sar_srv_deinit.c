/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly shows the relocations but not the string bytes. To preserve
 * the error calls, provide these symbols with the exact NUL-terminated contents
 * of .LC4, .LC5, and .LC6, respectively, from sar_srv.c.o.
 */

int sar_srv_deinit(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid SAR Config Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("SAR Config Server only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No SAR Config Server context provided");
        return -22;
    }

    return 0;
}
