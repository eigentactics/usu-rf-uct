/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];

typedef uint32_t mesh_cfg_word_t __attribute__((__may_alias__));

uint32_t esp_mesh_set_ap_authmode(uint32_t authmode)
{
    if (authmode > 17u)
        return 0x4008u;

    volatile uint8_t *flags = &g_mesh_ext_cfg[204];
    uint8_t old_flags = *flags;

    *(volatile mesh_cfg_word_t *)(void *)&g_mesh_ext_cfg[200] = authmode;
    *flags = (uint8_t)(old_flags | 1u);

    return 0u;
}
