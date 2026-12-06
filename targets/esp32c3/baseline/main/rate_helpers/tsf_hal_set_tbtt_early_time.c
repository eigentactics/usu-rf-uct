/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_set_tbtt_early_time(uint32_t index, uint32_t early_time)
{
    if (index > 3u)
        return -1;

    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(index));
    WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(index)) =
        (value & WIFI_TSF_TBTT_INTERVAL_MASK) |
        (early_time << WIFI_TSF_TBTT_EARLY_TIME_SHIFT);
    return 0;
}
