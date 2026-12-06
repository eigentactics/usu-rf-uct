/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t wdt_init(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    *(volatile uint32_t *)(uintptr_t)0x6001f04cU = a1;
    *(volatile uint32_t *)(uintptr_t)0x6001f050U = a2;
    *(volatile uint32_t *)(uintptr_t)0x6001f054U = a3;

    volatile uint32_t *const config =
        (volatile uint32_t *)(uintptr_t)0x6001f048U;
    uint32_t value = *config;
    *config = value | UINT32_C(0x80000000);

    return a0;
}
