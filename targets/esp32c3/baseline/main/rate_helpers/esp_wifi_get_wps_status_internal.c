/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t *g_misc_nvs;

uint32_t esp_wifi_get_wps_status_internal(void)
{
    uint32_t status;
    memcpy(&status, g_misc_nvs + 8, sizeof status);
    return status;
}
