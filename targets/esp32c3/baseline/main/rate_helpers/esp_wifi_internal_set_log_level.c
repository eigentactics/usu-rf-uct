/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;

int esp_wifi_internal_set_log_level(uint32_t level)
{
    if (level > 7u)
        return -1;

    g_log_level = level;
    return 0;
}
