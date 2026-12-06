/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_cca_hw_intr_set(uint32_t value)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x60011084u;
    uint32_t previous = *reg;
    uint32_t updated = (previous & 0xfff7ffffu) | (value << 19);

    *reg = updated;
    return updated;
}
