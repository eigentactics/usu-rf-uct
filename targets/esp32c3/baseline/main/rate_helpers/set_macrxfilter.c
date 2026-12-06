/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t set_macrxfilter(uint32_t enable)
{
    uint32_t first = MMIO32(0x600330d8u);

    if (enable != 0u) {
        MMIO32(0x600330d8u) = first | 0x0du;
        MMIO32(0x600330dcu) |= 0x0du;
        MMIO32(0x600330e0u) |= 0x0du;
        MMIO32(0x600330e4u) |= 0x0du;
    } else {
        MMIO32(0x600330d8u) = first & ~0x0du;
        MMIO32(0x600330dcu) &= ~0x0du;
        MMIO32(0x600330e0u) &= ~0x0du;
        MMIO32(0x600330e4u) &= ~0x0du;
    }

    MMIO32(0x600330d8u) &= ~0x800u;
    MMIO32(0x600330dcu) &= ~0x800u;
    MMIO32(0x600330e0u) &= ~0x800u;
    MMIO32(0x600330e4u) &= ~0x800u;

    return enable;
}
