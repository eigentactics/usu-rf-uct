/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t *Plcp0AddrGet(uint32_t);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t tx_data_frame(void *arg)
{
    const uint32_t timeout = (uint32_t)(uintptr_t)arg;
    volatile uint32_t *const plcp = Plcp0AddrGet(10u);

    REG32(0x60033c04u) = 0x40000002u;
    REG32(0x60033c34u) |= 0x80u;
    REG32(0x60033c40u) |= 0x80u;
    *plcp |= 0xc0000000u;

    const uint32_t start = REG32(0x60035000u);

    for (;;) {
        if ((REG32(0x60033c3cu) & 0x80u) != 0u) {
            REG32(0x60033c40u) |= 0x80u;
            return REG32(0x60033c68u);
        }

        const uint32_t now = REG32(0x60035000u);
        if ((uint32_t)(now - start) >= timeout)
            return UINT32_MAX;
    }
}

#undef REG32
