/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_set_timer_intr_disable(uint32_t timer)
{
    if (timer > 3u)
        return -1;

    const uint32_t mask = ~WIFI_TSF_INT_TIMER(timer);
    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_INT_CLR_REG);
    WIFI_MAC_REG32(WIFI_TSF_INT_CLR_REG) = value & mask;

    value = WIFI_MAC_REG32(WIFI_TSF_INT_ENA_REG);
    WIFI_MAC_REG32(WIFI_TSF_INT_ENA_REG) = value & mask;
    return 0;
}
