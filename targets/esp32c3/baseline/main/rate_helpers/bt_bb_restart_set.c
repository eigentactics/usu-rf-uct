/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static inline void update_reg(uintptr_t address, uint32_t mask, uint32_t bits)
{
    volatile uint32_t *reg = (volatile uint32_t *)address;
    uint32_t value = *reg;
    *reg = (value & mask) | bits;
}

void bt_bb_restart_set(void)
{
    update_reg(0x6001c084u, 0xffe07fffu, 0x00188000u);
    update_reg(0x600118acu, 0xfffc0fffu, 0x00031000u);
    update_reg(0x6001c084u, 0xffff81ffu, 0x00001e00u);
    update_reg(0x600118a4u, 0xffffffc0u, 0x0000000fu);
    update_reg(0x6001c058u, 0xffdfffffu, 0x00000000u);
    update_reg(0x60011888u, 0xefffffffu, 0x00000000u);
    update_reg(0x6001c090u, 0x03ffffffu, 0xd8000000u);
    update_reg(0x600118acu, 0xfffff03fu, 0x00000d80u);
    update_reg(0x6001c090u, 0xfc0fffffu, 0x00a00000u);
    update_reg(0x600118a4u, 0xf81fffffu, 0x01400000u);
    update_reg(0x6001c1a0u, 0xffffffc0u, 0x0000000cu);
    update_reg(0x600118a4u, 0xffe07fffu, 0x00050000u);
    update_reg(0x6001c1a0u, 0xfffff03fu, 0x00000c40u);
    update_reg(0x600118acu, 0xffffffc0u, 0x00000031u);
}
