/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_set_tbtt_intr_enable(uint32_t index)
{
    if (index > 3u)
        return -1;

    const uint32_t mask = WIFI_TSF_INT_TBTT(index);
    WIFI_MAC_REG32(WIFI_TSF_INT_CLR_REG) |= mask;
    WIFI_MAC_REG32(WIFI_TSF_INT_ENA_REG) |= mask;
    return 0;
}
