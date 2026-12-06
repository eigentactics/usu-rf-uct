/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *df_srv;
extern int bt_mesh_ext_model_in_primary(void *model);
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void bt_mesh_directed_forwarding_deinit(void);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

int df_srv_deinit(void *model)
{
    if (model == 0) {
        bt_mesh_lib_log_error("Invalid Directed Forwarding Server model");
        return -22;
    }
    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Directed Forwarding Server only allowed in primary element");
        return -22;
    }
    if (bt_mesh_ext_model_get_user_data(model) == 0) {
        bt_mesh_lib_log_error("No Directed Forwarding Server context provided");
        return -22;
    }
    bt_mesh_directed_forwarding_deinit();
    df_srv = 0;
    return 0;
}
