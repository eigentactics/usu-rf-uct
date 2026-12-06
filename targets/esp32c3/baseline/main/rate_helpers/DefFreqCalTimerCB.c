/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t CanDoFreqCal;

void DefFreqCalTimerCB(void)
{
    CanDoFreqCal = 1;
}
