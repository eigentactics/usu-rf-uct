/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t *bt_mesh_ext_config_get(void);
extern void **bt_mesh_ext_funcs_get(void);

void df_server_state_change(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    uint8_t cb_flag = bt_mesh_ext_config_get()[85];
    ((void (*)(uint8_t, uint32_t, uint32_t, uint32_t, uint32_t))bt_mesh_ext_funcs_get()[696 / 4])(
        cb_flag, a0, a1, a2, a3);
}
