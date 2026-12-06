/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int tsf_hal_set_timer_rf_ctrl_enable(uint32_t timer)
{
    return (timer < UINT32_C(4)) ? 0 : -1;
}
