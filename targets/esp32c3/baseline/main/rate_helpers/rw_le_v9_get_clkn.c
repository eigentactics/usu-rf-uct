/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_get_clkn(void)
{
    volatile uint32_t *const clock_reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x6003101c);
    const uint32_t latch_bit = UINT32_C(0x80000000);

    *clock_reg = *clock_reg | latch_bit;
    while ((*clock_reg & latch_bit) != 0) {
    }

    /* Read again after the latch bit clears. */
    return *clock_reg & UINT32_C(0x0fffffff);
}
