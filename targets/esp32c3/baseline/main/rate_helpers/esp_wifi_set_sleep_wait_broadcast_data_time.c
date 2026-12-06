/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int ic_set_sleep_wait_broadcast_data_time(uint32_t);

int esp_wifi_set_sleep_wait_broadcast_data_time(uint32_t time)
{
    return ic_set_sleep_wait_broadcast_data_time(time);
}
