/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_cs_set_freq(uint32_t base, uint32_t freq)
{
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)(base + 16u);
    uint32_t value = *reg;

    *reg = (value & ~UINT32_C(63)) | (freq & UINT32_C(63));
    return base;
}
