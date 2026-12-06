/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t rw_bt_v9_rx_status_print(uint32_t addr)
{
    const volatile uint32_t *const status =
        (const volatile uint32_t *)(uintptr_t)addr;

    const uint32_t first = status[0];
    const uint32_t rssi_word = status[2];
    const uint32_t second = status[0];

    if ((second & UINT32_C(0x8000)) == 0 ||
        (first & UINT32_C(0x10000)) != 0)
        return addr;

    int rssi = (int)(rssi_word & UINT32_C(0xff));
    if (rssi >= 128)
        rssi -= 256;

    return (uint32_t)phy_printf("\nrx%3x rssi%d\n",
                                (unsigned int)((first >> 16) & UINT32_C(0x1ff)),
                                rssi);
}
