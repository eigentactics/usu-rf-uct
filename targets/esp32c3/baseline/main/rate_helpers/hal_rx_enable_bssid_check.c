/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

void hal_rx_enable_bssid_check(uint32_t index)
{
    uint32_t address = (index + UINT32_C(0x1800cc36)) << 2;
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)address;
    uint32_t value = *reg;
    *reg = value | UINT32_C(2);
}
