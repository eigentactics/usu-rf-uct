/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>

struct bt_mesh_model;

extern void *odp_srv;
extern bool bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The listing identifies .LC0, .LC1, and .LC2 but does not show their
 * contents. To preserve the logging arguments, supply these three arrays
 * at link time with the exact bytes from the corresponding object constants.
 */

int odp_srv_deinit(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid On-Demand Private Proxy Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("On-Demand Private Proxy Server only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No On-Demand Private Proxy Server context provided");
        return -22;
    }

    odp_srv = NULL;
    return 0;
}
