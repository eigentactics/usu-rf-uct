/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t w57_arch_main_CSWTCH_532[];

uint32_t btdm_lpclk_select_src(uint32_t src)
{
    if (src > 3u)
        return 0;

    const uint8_t *entry = w57_arch_main_CSWTCH_532 + 4u * src;
    const uint32_t bits = (uint32_t)entry[0]
                        | ((uint32_t)entry[1] << 8)
                        | ((uint32_t)entry[2] << 16)
                        | ((uint32_t)entry[3] << 24);
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x600c0024u;

    const uint32_t old = *reg;
    *reg = (old & 0x00fff000u) | bits;
    return (*reg & bits) != 0u;
}
