/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t cfr_set_reg(uint32_t value)
{
    volatile uint32_t *const reg0 =
        (volatile uint32_t *)(uintptr_t)0x600061d8u;
    volatile uint32_t *const reg1 =
        (volatile uint32_t *)(uintptr_t)0x600061dcu;

    uint32_t first = *reg0;
    first = (first & 0xfffffc00u) | (value & 0x000003ffu);
    *reg0 = first;

    uint32_t second = *reg1;
    second = (second & 0xfff003ffu) | ((value & 0x000003ffu) << 10);
    *reg1 = second;

    return second;
}
