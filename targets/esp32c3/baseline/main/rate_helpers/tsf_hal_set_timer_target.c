/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_set_timer_target(uint32_t timer, uint32_t target)
{
    if (timer > 3u)
        return -1;

    WIFI_MAC_REG32(WIFI_TSF_TIMER_TARGET_REG(timer)) = target;
    return 0;
}
