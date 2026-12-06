/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_get_counter_value(uint32_t counter, uint32_t *low, uint32_t *high)
{
    if (counter > 3u)
        return -1;

    const uint32_t mask = WIFI_TSF_CTRL_READ(counter);
    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_CTRL_REG);
    WIFI_MAC_REG32(WIFI_TSF_CTRL_REG) = value | mask;
    if (low != 0)
        *low = WIFI_MAC_REG32(WIFI_TSF_VALUE_LO_REG);
    if (high != 0)
        *high = WIFI_MAC_REG32(WIFI_TSF_VALUE_HI_REG);
    value = WIFI_MAC_REG32(WIFI_TSF_CTRL_REG);
    WIFI_MAC_REG32(WIFI_TSF_CTRL_REG) = value & ~mask;
    return 0;
}
