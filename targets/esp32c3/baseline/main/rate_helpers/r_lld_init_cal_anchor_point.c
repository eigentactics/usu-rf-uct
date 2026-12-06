/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_lld_init_cal_anchor_point(uint32_t a, uint32_t b, uint32_t c)
{
    return (a + b + c) & UINT32_C(0x0fffffff);
}
