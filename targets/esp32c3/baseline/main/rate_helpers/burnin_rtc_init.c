/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t timers_wdt_init(uint32_t, uint32_t, uint32_t);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t burnin_rtc_init(void)
{
    uint32_t selector = MMIO32(0x60008038u) & 0x3fu;
    uint32_t control = MMIO32(0x60008018u);

    MMIO32(0x60008018u) = control & 0xdfffffffu;

    if (selector >= 7u && selector <= 9u) {
        uint32_t count = MMIO32(0x60008050u);
        MMIO32(0x60008050u) = count + 1u;
    }

    uint32_t result = timers_wdt_init(0u, 3u, 0x40000u);
    MMIO32(0x60033d04u) = 0u;
    return result;
}
