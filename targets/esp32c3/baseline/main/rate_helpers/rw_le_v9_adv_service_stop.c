/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rf_rw_v9_le_disable(void);
extern int phy_printf(const char *, ...);

uint32_t rw_le_v9_adv_service_stop(void)
{
    rf_rw_v9_le_disable();

    *(volatile uint32_t *)(uintptr_t)0x60031000u |= UINT32_C(0x80000000);
    *(volatile uint32_t *)(uintptr_t)0x60020000u &= UINT32_C(0x7fffffff);
    *(volatile uint32_t *)(uintptr_t)0x6002007cu |= UINT32_C(1);

    return (uint32_t)phy_printf("LE ADV STOP!\n");
}
