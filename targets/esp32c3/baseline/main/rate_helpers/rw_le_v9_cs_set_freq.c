/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_cs_set_freq(uint32_t base, uint32_t freq)
{
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)(base + 20u);
    uint32_t value = *reg;

    value = (value & UINT32_C(0xffc0ffff)) |
            ((freq & UINT32_C(0x3f)) << 16);
    *reg = value;

    return base;
}
