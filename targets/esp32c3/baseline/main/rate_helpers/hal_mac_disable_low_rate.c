/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void phy_disable_low_rate(void);

void hal_mac_disable_low_rate(void)
{
    phy_disable_low_rate();

    *(volatile uint32_t *)(uintptr_t)0x60033410u = 0x00090a0bu;
    *(volatile uint32_t *)(uintptr_t)0x60033414u = 0x00050100u;
    *(volatile uint32_t *)(uintptr_t)0x60033404u = 0x00090a0bu;
    *(volatile uint32_t *)(uintptr_t)0x60033408u = 0x00050100u;
}
