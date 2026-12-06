/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

extern uint64_t s_tbttstart;

typedef uint32_t alias_u32 __attribute__((__may_alias__));

int tsf_hal_set_tbtt_start_time(uint32_t index, uint32_t low, uint32_t high)
{
    if (index > 3u)
        return -1;

    /* Retail stores the two halves as separate words, low first. */
    volatile alias_u32 *start = (volatile alias_u32 *)&s_tbttstart;
    start[0] = low;
    start[1] = high;

    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_TBTT_START_REG);
    WIFI_MAC_REG32(WIFI_TSF_TBTT_START_REG) =
        (value & ~WIFI_TSF_TBTT_START_MASK) | (low & WIFI_TSF_TBTT_START_MASK);
    value = WIFI_MAC_REG32(WIFI_TSF_CTRL_REG);
    WIFI_MAC_REG32(WIFI_TSF_CTRL_REG) = value | WIFI_TSF_CTRL_TBTT_START_LOAD(index);
    return 0;
}
