/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);
extern void phy_get_romfunc_addr(void);
extern void phy_init(void);

uint32_t phy_test_init(void)
{
    phy_printf("phy_test_init  start\n");
    phy_get_romfunc_addr();

    *(volatile uint32_t *)(uintptr_t)0x60026014u = UINT32_MAX;

    phy_init();
    return (uint32_t)phy_printf("phy_test_init done: %d, %s, %s, %s\n",
                                12, "8bd8c6fc", "Apr 13 2026", "18:46:26");
}
