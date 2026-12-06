/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_get_timer_target(uint32_t timer, uint32_t *low, uint32_t *high)
{
    if (timer > 3u)
        return -1;
    if (low != 0)
        *low = WIFI_MAC_REG32(WIFI_TSF_TIMER_TARGET_REG(timer));
    if (high != 0)
        *high = 0;
    return 0;
}
