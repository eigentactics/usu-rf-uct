/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t *g_misc_nvs;

uint32_t esp_wifi_get_wps_type_internal(void)
{
    uint32_t wps_type;
    memcpy(&wps_type, g_misc_nvs + 4, sizeof wps_type);
    return wps_type;
}
