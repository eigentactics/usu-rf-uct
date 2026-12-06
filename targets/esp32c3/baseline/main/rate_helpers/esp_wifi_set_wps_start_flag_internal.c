/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int wifi_set_wps_start_flag(uint8_t);

int esp_wifi_set_wps_start_flag_internal(uint8_t flag)
{
    return wifi_set_wps_start_flag(flag);
}
