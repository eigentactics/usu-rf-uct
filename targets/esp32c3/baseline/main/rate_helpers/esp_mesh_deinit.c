/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_inited;
extern int32_t esp_mesh_stop(void);

uint32_t esp_mesh_deinit(void)
{
    if (g_is_mesh_inited != 0)
        return (uint32_t)esp_mesh_stop();

    return 0;
}
