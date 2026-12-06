/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t __start_toggle(uint32_t alarm, uint32_t timer, uint32_t a2,
                        uint32_t a3, uint32_t a4, uint32_t a5, uint32_t a6)
{
    (void)a2;
    (void)a3;
    (void)a4;
    (void)a5;
    (void)a6;

    if (timer > 1u)
        __builtin_trap();

    const uintptr_t base = timer == 0u ? 0x6001f000u : 0x60020000u;

    MMIO32(base) |= 0x60000400u;
    MMIO32(base + 0x70u) |= 1u;
    MMIO32(base) = (MMIO32(base) & 0xe0001fffu) | 0x000a0000u;
    MMIO32(base + 0x10u) = alarm;
    MMIO32(base + 0x14u) = 0u;
    MMIO32(base + 0x18u) = 0u;
    MMIO32(base + 0x1cu) = 0u;
    MMIO32(base + 0x20u) = 0u;
    MMIO32(base) |= 0x80000000u;

    return alarm;
}

#undef MMIO32
