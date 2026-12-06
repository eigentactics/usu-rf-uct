/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;

uint32_t phy_close_lna(uint32_t enable)
{
    typedef uint32_t (*phy_call1)(uint32_t);
    typedef uint32_t (*phy_call3)(uint32_t, uint32_t, uint32_t);

    if (enable != 0) {
        ((phy_call1)g_phyFuns[117])(enable);
        return ((phy_call3)g_phyFuns[115])(0, 1, 0);
    }

    uint32_t result = ((phy_call1)g_phyFuns[118])(enable);
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x6002600c);

    *reg = *reg & ~UINT32_C(2);
    *reg = *reg | UINT32_C(2);

    return result;
}
