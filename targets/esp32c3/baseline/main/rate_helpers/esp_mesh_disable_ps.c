/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern int32_t esp_wifi_set_ps(int ps_type);

uint32_t esp_mesh_disable_ps(void)
{
    if (g_is_mesh_started != 0)
        return UINT32_C(0x4006);

    return (uint32_t)esp_wifi_set_ps(0);
}
