/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t xswap(uint32_t x)
{
    return ((x << 8) & UINT32_C(0xff00ff00)) |
           ((x >> 8) & UINT32_C(0x00ff00ff));
}
