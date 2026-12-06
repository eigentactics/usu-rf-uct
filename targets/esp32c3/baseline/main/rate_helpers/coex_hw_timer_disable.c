/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void coex_hw_timer_disable(uint32_t idx)
{
    COEX_REG(COEX_HW_TIMER_CTRL_REG(idx)) &= ~COEX_HW_TIMER_ENABLE;
}
