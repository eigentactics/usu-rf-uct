/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

void coex_pti_v2(void)
{
    MMIO32(0x6001c080u) &= ~0x000000c0u;
    MMIO32(0x60031530u) |= 0x000000f0u;
    MMIO32(0x60031150u) |= 0x000000f0u;

    MMIO32(0x60035084u) = (MMIO32(0x60035084u) & 0xfff000ffu) | 0x00003c00u;
    MMIO32(0x6003509cu) = (MMIO32(0x6003509cu) & 0x0000ffffu) | 0x00140000u;
    MMIO32(0x60035098u) = (MMIO32(0x60035098u) & 0x0000ffffu) | 0x06400000u;
    MMIO32(0x6003509cu) = (MMIO32(0x6003509cu) & 0xffff0000u) | 0x00000064u;
    MMIO32(0x60035084u) |= 0x00000001u;
    MMIO32(0x60035084u) = (MMIO32(0x60035084u) & 0xf0ffffffu) | 0x0c000000u;

    MMIO32(0x60031530u) |= 0x00000001u;
    MMIO32(0x60031150u) |= 0x00000001u;
    MMIO32(0x60031048u) |= 0x00000100u;
    MMIO32(0x60031048u) |= 0x000000f0u;
}
