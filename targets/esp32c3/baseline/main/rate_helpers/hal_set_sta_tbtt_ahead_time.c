/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_set_sta_tbtt_ahead_time(uint32_t ahead_time)
{
    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(0));
    WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(0)) =
        (value & WIFI_TSF_TBTT_INTERVAL_MASK) |
        (ahead_time << WIFI_TSF_TBTT_EARLY_TIME_SHIFT);
}
