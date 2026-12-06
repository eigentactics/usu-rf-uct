/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t btdm_con_maxevtime_cal_impl(uint32_t a0, uint32_t a1);

uint32_t btdm_con_maxevtime_cal(uint32_t a0, uint32_t a1)
{
    return btdm_con_maxevtime_cal_impl(a0, a1);
}
