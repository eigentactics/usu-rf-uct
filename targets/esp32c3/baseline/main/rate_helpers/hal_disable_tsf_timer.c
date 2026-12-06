/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_disable_tsf_timer(uint32_t timer)
{
    if (timer > 3u)
        return;

    volatile uint32_t *const timer_reg = &WIFI_MAC_REG32(WIFI_TSF_TIMER_CTRL_REG(timer));
    uint32_t value = *timer_reg;
    *timer_reg = value & ~WIFI_TSF_TIMER_ENABLE;

    value = WIFI_MAC_REG32(WIFI_TSF_INT_ENA_REG);
    WIFI_MAC_REG32(WIFI_TSF_INT_ENA_REG) = value & ~WIFI_TSF_INT_TIMER(timer);
}
