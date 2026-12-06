/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void hal_enable_sta_dump_beacon(void)
{
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)0x600330e8u;
    uint32_t value = *reg;

    *reg = (value & 0xffff00ffu) | 0x00008100u;
    value = *reg;
    *reg = value | 0x000000ffu;
}
