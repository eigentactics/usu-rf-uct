/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_disable_tsf_timer_wakeup(uint32_t timer)
{
    WIFI_MAC_REG32(WIFI_TSF_TIMER_CTRL_REG(timer)) &= ~WIFI_TSF_TIMER_SOC_WAKEUP;
}
