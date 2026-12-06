/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_ke_time(void);

uint32_t r_ke_time_past(uint32_t time)
{
    uint32_t elapsed = r_ke_time() - time;
    return ((elapsed >> 22) ^ UINT32_C(1)) & UINT32_C(1);
}
