/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static inline void mmio_update(uintptr_t address, uint32_t mask, uint32_t bits)
{
    volatile uint32_t *reg = (volatile uint32_t *)address;
    uint32_t value = *reg;
    *reg = (value & mask) | bits;
}

void bt_bb_detect_set(void)
{
    mmio_update(0x6001c1a0u, 0xffe1ffffu, 0x001a0000u);
    mmio_update(0x600118acu, 0xff87ffffu, 0x00680000u);
    mmio_update(0x6001c07cu, 0xf0ffffffu, 0x03000000u);
    mmio_update(0x600118a0u, 0xf0ffffffu, 0x03000000u);
    mmio_update(0x600118a8u, 0xff83ffffu, 0x00100000u);
    mmio_update(0x6001c080u, 0xffffffc1u, 0x00000008u);
}
