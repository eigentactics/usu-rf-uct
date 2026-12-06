/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_rx_rssi_get(uint32_t addr)
{
    const volatile uint32_t *reg =
        (const volatile uint32_t *)(uintptr_t)(addr + 8u);
    uint32_t low = *reg & 0xffu;

    return (low ^ 0x80u) - 0x80u;
}
