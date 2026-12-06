/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_mesh_init_ps_type;

typedef enum {
    WIFI_PS_NONE = 0,
    WIFI_PS_MIN_MODEM = 1,
    WIFI_PS_MAX_MODEM = 2
} wifi_ps_type_t;

extern int32_t esp_wifi_get_ps(wifi_ps_type_t *type);

uint32_t esp_mesh_is_ps_enabled(void)
{
    if (g_is_mesh_started != 0)
        return g_mesh_init_ps_type != 0;

    wifi_ps_type_t type = WIFI_PS_NONE;
    (void)esp_wifi_get_ps(&type);
    return type == WIFI_PS_MIN_MODEM;
}
