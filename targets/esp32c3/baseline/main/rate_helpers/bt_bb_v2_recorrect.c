/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

void bt_bb_v2_recorrect(void)
{
    MMIO32(0x6001c080u) =
        (MMIO32(0x6001c080u) & 0x1fffffffu) | 0x40000000u;
    MMIO32(0x60011840u) =
        (MMIO32(0x60011840u) & 0xffffe3ffu) | 0x00000800u;
    MMIO32(0x6001c084u) &= 0xbfffffffu;

    MMIO32(0x60011868u) |= 0x00002000u;
    MMIO32(0x60011868u) |= 0x00000020u;
    MMIO32(0x60011868u) |= 0x00001000u;
    MMIO32(0x60011868u) =
        (MMIO32(0x60011868u) & 0xffffffe0u) | 0x0000000au;

    MMIO32(0x600118b0u) =
        (MMIO32(0x600118b0u) & 0xffffc1ffu) | 0x00001400u;
    MMIO32(0x600118b0u) =
        (MMIO32(0x600118b0u) & 0xfffffe0fu) | 0x000000a0u;
}

#undef MMIO32
