/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

static inline unsigned int coex_pti_read(uintptr_t address)
{
    return (unsigned int)*(volatile uint32_t *)address;
}

void coex_pti_print(void)
{
    phy_printf("COEX_CONF:0x%x\n", coex_pti_read(0x60035084u));
    phy_printf("COEX_WAIT0:0x%x\n", coex_pti_read(0x60035098u));
    phy_printf("COEX_WAIT1:0x%x\n", coex_pti_read(0x6003509cu));
    phy_printf("BT0x130:0x%x\n", coex_pti_read(0x60031530u));
    phy_printf("LE0x150:0x%x\n", coex_pti_read(0x60031150u));
    phy_printf("0x60031048:0x%x\n", coex_pti_read(0x60031048u));
}
