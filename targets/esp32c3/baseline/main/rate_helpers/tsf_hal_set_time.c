/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int tsf_hal_set_counter_value(uint32_t, uint32_t, uint32_t);

int tsf_hal_set_time(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    return tsf_hal_set_counter_value(arg0, arg1, arg2);
}
