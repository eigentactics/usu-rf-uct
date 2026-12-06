/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_set_sta_tsf(uint32_t low, uint32_t high)
{
    WIFI_MAC_REG32(WIFI_TSF_LOAD_LO_REG) = low;
    WIFI_MAC_REG32(WIFI_TSF_LOAD_HI_REG) = high;
    WIFI_MAC_REG32(WIFI_TSF_CTRL_REG) |= WIFI_TSF_CTRL_LOAD(0);
}
