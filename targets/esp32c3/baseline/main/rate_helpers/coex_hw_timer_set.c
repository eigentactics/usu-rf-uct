/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void coex_hw_timer_set(uint32_t idx, uint32_t requester, uint32_t pti,
                       uint32_t latency, uint32_t duration)
{
    volatile uint32_t *ctrl = &COEX_REG(COEX_HW_TIMER_CTRL_REG(idx));

    if (requester == COEX_REQUESTER_BT)
        *ctrl |= COEX_HW_TIMER_BT;
    else
        *ctrl &= ~COEX_HW_TIMER_BT;

    *ctrl = (*ctrl & ~COEX_HW_TIMER_PTI_MASK) | ((pti & 0x0f) << COEX_HW_TIMER_PTI_SHIFT);
    *ctrl = (*ctrl & ~COEX_HW_TIMER_DURATION_MASK) | (duration & COEX_HW_TIMER_DURATION_MASK);

    COEX_REG(COEX_HW_TIMER_DEADLINE_REG(idx)) = COEX_REG(COEX_HW_TIME_REG) + latency;
}
