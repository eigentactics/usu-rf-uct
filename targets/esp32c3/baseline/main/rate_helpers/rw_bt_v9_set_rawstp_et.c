/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_set_rawstp_et(uint32_t addr, uint32_t value)
{
    volatile uint32_t *const low = (volatile uint32_t *)(uintptr_t)addr;
    volatile uint32_t *const high =
        (volatile uint32_t *)(uintptr_t)(addr + 4u);

    *low = (*low & 0x0000ffffu) | (value << 16);
    *high = (*high & 0xfffff000u) | ((value >> 16) & 0x00000fffu);

    return addr;
}
