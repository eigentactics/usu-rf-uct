/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t get_rfrx_sat(void)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x8cu);
    uint32_t count = 0;

    for (uint32_t remaining = 100; remaining != 0; --remaining) {
        uint32_t sample = *reg;
        count += ((sample >> 12) & 0x7fu) == 49u;
    }

    return count;
}
