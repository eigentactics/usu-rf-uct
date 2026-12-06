/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t esp_origin_mac(void)
{
    const uint32_t lo = *(volatile const uint32_t *)(uintptr_t)0x60008844u;
    const uint32_t hi = *(volatile const uint32_t *)(uintptr_t)0x60008848u;

    return (uint32_t)phy_printf("mac_addr:%02x:%02x:%02x:%02x:%02x:%02x\n",
                                (unsigned int)((hi >> 8) & 0xffu),
                                (unsigned int)(hi & 0xffu),
                                (unsigned int)(lo >> 24),
                                (unsigned int)((lo >> 16) & 0xffu),
                                (unsigned int)((lo >> 8) & 0xffu),
                                (unsigned int)(lo & 0xffu));
}
