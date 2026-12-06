/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_kick_start(uint32_t value)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60031500u;
    uint32_t low = value & 0x0fu;
    uint32_t current = *reg;

    *reg = (current & ~0x0fu) | low;
    current = *reg;
    *reg = current | 0x80000000u;

    return low;
}
