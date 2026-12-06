/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int tsf_hal_set_timer_modem_wakeup_disable(uint32_t timer)
{
    return (int)(timer < UINT32_C(4)) - 1;
}
