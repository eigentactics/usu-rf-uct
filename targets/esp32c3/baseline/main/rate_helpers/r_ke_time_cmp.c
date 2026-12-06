/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_ke_time_cmp(uint32_t a, uint32_t b)
{
    uint32_t delta = a - b;
    return ((delta >> 22) ^ UINT32_C(1)) & UINT32_C(1);
}
