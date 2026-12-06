/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void *bt_mesh_ext_funcs_get(void);

void update_forwarding_table_update_id(void *sub)
{
    if (!sub) {
        bt_mesh_lib_log_warn("Update FDT update_id failed");
        return;
    }
    void **funcs = (void **)bt_mesh_ext_funcs_get();
    void (*fn)(void *) = (void (*)(void *))funcs[532 / 4];
    fn(sub);
}
