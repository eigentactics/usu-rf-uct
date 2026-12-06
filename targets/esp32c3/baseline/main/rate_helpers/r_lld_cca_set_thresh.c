/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_lld_cca_set_thresh(uint32_t threshold)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x600110b8u;
    const uint32_t old_value = *reg;
    const uint32_t mask = 0x1feu;
    const uint32_t new_value = (old_value & ~mask) | ((threshold << 1) & mask);

    *reg = new_value;
    return new_value;
}
