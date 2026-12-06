/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_enable_tsf_timer(uint32_t timer)
{
    if (timer > 3u)
        return;

    const uint32_t mask = WIFI_TSF_INT_TIMER(timer);
    volatile uint32_t *const timer_reg = &WIFI_MAC_REG32(WIFI_TSF_TIMER_CTRL_REG(timer));

    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_INT_CLR_REG);
    WIFI_MAC_REG32(WIFI_TSF_INT_CLR_REG) = value | mask;

    value = WIFI_MAC_REG32(WIFI_TSF_INT_ENA_REG);
    WIFI_MAC_REG32(WIFI_TSF_INT_ENA_REG) = value | mask;

    value = *timer_reg;
    *timer_reg = value | WIFI_TSF_TIMER_ENABLE;
}
