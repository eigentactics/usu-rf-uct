/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];

uint32_t esp_mesh_get_ap_authmode(void)
{
    uint32_t authmode;

    __asm__("lw %0, 200(%1)"
            : "=r"(authmode)
            : "r"(g_mesh_ext_cfg), "m"(g_mesh_ext_cfg));

    return authmode;
}
