/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t txon_set_part_6(uint32_t) __asm__("txon_set.part.6");

uint32_t txon_set(uint32_t value)
{
    if (value != 0)
        return txon_set_part_6(value);

    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x60006110u;

    *reg = *reg & 0xffffcfffu;
    *reg = *reg & 0xfffffcffu;
    *reg = *reg & 0xfffff3ffu;

    return value;
}
