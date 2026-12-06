/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_set_sta_tbtt_interval(uint32_t interval)
{
    uint32_t old = WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(0));
    WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(0)) =
        (old & ~WIFI_TSF_TBTT_INTERVAL_MASK) |
        ((interval >> WIFI_TSF_TU_SHIFT) & WIFI_TSF_TBTT_INTERVAL_MASK);
}
