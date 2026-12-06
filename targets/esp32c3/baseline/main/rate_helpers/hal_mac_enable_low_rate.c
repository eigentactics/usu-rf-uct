/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void phy_enable_low_rate(void);

void hal_mac_enable_low_rate(void)
{
    phy_enable_low_rate();

    *(volatile uint32_t *)(uintptr_t)0x60033410u = 0x0b0b0b0bu;
    *(volatile uint32_t *)(uintptr_t)0x60033414u = 0x0b0b0b0bu;
    *(volatile uint32_t *)(uintptr_t)0x60033404u = 0x0b0b0b0bu;
    *(volatile uint32_t *)(uintptr_t)0x60033408u = 0x0b0b0b0bu;
}
