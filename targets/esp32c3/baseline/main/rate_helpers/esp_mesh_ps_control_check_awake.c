/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t mesh_ps_control[80];

extern bool pm_is_open(void);
extern int esp_mesh_get_layer(void);

typedef uint32_t mesh_word_t __attribute__((__may_alias__));

static uint32_t mesh_ps_entry(uint32_t index)
{
    return *(const mesh_word_t *)(const void *)
        (mesh_ps_control + 36u + 4u * index);
}

uint32_t esp_mesh_ps_control_check_awake(uint32_t index)
{
    switch (index) {
    case 11:
        if (((const unsigned char *)&g_mesh_is_root)[0] != 0 ||
            !pm_is_open())
            return 1;
        return mesh_ps_control[33];

    case 12:
        if (((const unsigned char *)&g_mesh_is_root)[0] != 0 ||
            esp_mesh_get_layer() == 2)
            return 1;
        return mesh_ps_control[27];

    case 10:
        for (uint32_t i = 0; i < 10u; ++i) {
            if ((mesh_ps_entry(i) & 0x300u) == 0x300u)
                return 1;
        }
        return 0;

    default:
        if ((index & UINT32_C(0x80000000)) != 0 ||
            index >= g_mesh_ext_cfg[189])
            return 0;
        return (mesh_ps_entry(index) >> 9) & 1u;
    }
}
