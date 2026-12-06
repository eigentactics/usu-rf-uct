/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_set_counter_value(uint32_t counter, uint32_t low, uint32_t high)
{
    if (counter > 3u)
        return -1;

    WIFI_MAC_REG32(WIFI_TSF_LOAD_LO_REG) = low;
    WIFI_MAC_REG32(WIFI_TSF_LOAD_HI_REG) = high;
    uint32_t current = WIFI_MAC_REG32(WIFI_TSF_CTRL_REG);
    WIFI_MAC_REG32(WIFI_TSF_CTRL_REG) = current | WIFI_TSF_CTRL_LOAD(counter);
    return 0;
}
