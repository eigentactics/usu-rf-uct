/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void phy_get_romfunc_addr(void);
extern void phy_init(void);
extern void mac_init(void);
extern int phy_printf(const char *, ...);

uint32_t wifi_init(void)
{
    phy_get_romfunc_addr();
    phy_init();
    mac_init();
    return (uint32_t)phy_printf("wifi init end\n");
}
