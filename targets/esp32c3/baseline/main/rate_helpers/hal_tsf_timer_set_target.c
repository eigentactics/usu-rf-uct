/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_tsf_timer_set_target(uint32_t timer, uint32_t target)
{
    if (timer < 4u)
        WIFI_MAC_REG32(WIFI_TSF_TIMER_TARGET_REG(timer)) = target;
}
