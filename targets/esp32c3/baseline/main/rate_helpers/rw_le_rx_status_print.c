/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t rw_le_rx_status_print(uint32_t address)
{
    const volatile uint32_t *status =
        (const volatile uint32_t *)(uintptr_t)address;
    uint32_t first = status[0];
    uint32_t second = status[1];
    uint32_t latest = status[0];

    if ((latest & UINT32_C(0x8000)) == 0 ||
        (first & UINT32_C(0x10000)) != 0)
        return address;

    unsigned int rx = (unsigned int)((first >> 16) & UINT32_C(0x3ff));
    int rssi = (int)((second >> 16) & UINT32_C(0xff));
    if (rssi >= 128)
        rssi -= 256;

    return (uint32_t)phy_printf("rx%3x rssi%d\n", rx, rssi);
}
