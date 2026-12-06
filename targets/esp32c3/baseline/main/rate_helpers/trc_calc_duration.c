/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t trc_calc_duration(uint32_t a, uint32_t b)
{
    return a - b - (uint32_t)(a < b);
}
