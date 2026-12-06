/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_et_on_mask(uint32_t mask)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6003122cu;
    uint32_t value = *control;
    *control = value & 0x0000ffffu;

    for (uintptr_t addr = 0x3ffb0000u; addr < 0x3ffb0040u; addr += 4u) {
        *(volatile uint32_t *)addr = (mask & 1u) ? 0x02000302u : 0u;
        mask >>= 1;
    }

    return mask;
}
