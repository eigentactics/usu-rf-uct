/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ic_update_light_sleep_wake_ahead_time(uint32_t);

void esp_wifi_internal_update_light_sleep_wake_ahead_time(uint32_t wake_ahead_time)
{
    ic_update_light_sleep_wake_ahead_time(wake_ahead_time);
}
