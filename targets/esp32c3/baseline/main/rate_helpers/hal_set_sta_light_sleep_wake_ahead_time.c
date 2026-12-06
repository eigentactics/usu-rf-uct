/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_set_sta_light_sleep_wake_ahead_time(uint32_t wake_ahead_time)
{
    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_WAKEUP_REG);
    value = (value & ~WIFI_TSF_WAKEUP_EARLY_TIME_MASK) |
            (wake_ahead_time & WIFI_TSF_WAKEUP_EARLY_TIME_MASK);
    WIFI_MAC_REG32(WIFI_TSF_WAKEUP_REG) = value;
}
