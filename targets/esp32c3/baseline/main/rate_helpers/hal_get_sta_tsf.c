/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_get_sta_tsf(uint32_t *low, uint32_t *high)
{
    WIFI_MAC_REG32(WIFI_TSF_CTRL_REG) |= WIFI_TSF_CTRL_READ(0);
    if (low)
        *(volatile uint32_t *)low = WIFI_MAC_REG32(WIFI_TSF_VALUE_LO_REG);
    if (high)
        *(volatile uint32_t *)high = WIFI_MAC_REG32(WIFI_TSF_VALUE_HI_REG);
    WIFI_MAC_REG32(WIFI_TSF_CTRL_REG) &= ~WIFI_TSF_CTRL_READ(0);
}
