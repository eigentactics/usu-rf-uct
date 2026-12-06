/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

uint32_t bt_mesh_get_and_disable_directed_forwarding_state(void *sub)
{
    uint32_t state;
    if (sub == 0) {
        bt_mesh_lib_log_error("Invalid parameter");
        return 234;
    }
    state = ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[360 / 4])(sub);
    ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[364 / 4])(sub, 0);
    return state;
}
