/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t sampledeal(uint32_t sample)
{
    uint32_t low = sample & UINT32_C(0x3ff);
    return (low & UINT32_C(0x200)) ? low - UINT32_C(0x400) : low;
}
