/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t print_efuse_mac(void)
{
    unsigned int low = *(volatile const uint32_t *)(uintptr_t)0x60008844u;
    unsigned int high = *(volatile const uint32_t *)(uintptr_t)0x60008848u;

    return (uint32_t)phy_printf("efuse_MAC: 0x%x-%x\n", low, high);
}
