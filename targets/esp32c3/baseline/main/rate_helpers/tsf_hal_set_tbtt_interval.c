/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_set_tbtt_interval(uint32_t index, uint32_t interval)
{
    if (index > 3u)
        return -1;

    volatile uint32_t *reg = &WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(index));
    uint32_t field = (interval >> WIFI_TSF_TU_SHIFT) & WIFI_TSF_TBTT_INTERVAL_MASK;
    uint32_t previous = *reg;
    *reg = (previous & ~WIFI_TSF_TBTT_INTERVAL_MASK) | field;
    return 0;
}
