/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern int32_t esp_mesh_get_layer(void);
extern uint32_t pm_is_waked(void);

uint32_t esp_mesh_is_device_active(void)
{
    if (esp_mesh_get_layer() == -1)
        return 1;

    const unsigned char root =
        *(const volatile unsigned char *)&g_mesh_is_root;

    if (root != 0)
        return root;

    return pm_is_waked();
}
