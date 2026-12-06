/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t set_mac_filter(uint32_t first, uint32_t second)
{
    volatile uint32_t *const regs = (volatile uint32_t *)(uintptr_t)0x60033000u;

    regs[0x40u / 4u] = first;
    regs[0x44u / 4u] = second;
    regs[0xdcu / 4u] = 15u;
    regs[0xe0u / 4u] = 15u;
    regs[0xe4u / 4u] = 15u;
    regs[0x60u / 4u] = UINT32_MAX;
    regs[0x64u / 4u] = 0x1ffffu;

    return first;
}
