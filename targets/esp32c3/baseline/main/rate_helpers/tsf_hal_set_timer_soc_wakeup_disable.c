/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_set_timer_soc_wakeup_disable(uint32_t timer)
{
    if (timer > 3u)
        return -1;

    WIFI_MAC_REG32(WIFI_TSF_TIMER_CTRL_REG(timer)) &= ~WIFI_TSF_TIMER_SOC_WAKEUP;
    return 0;
}
