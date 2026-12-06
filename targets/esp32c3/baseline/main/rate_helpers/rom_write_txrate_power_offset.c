/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

static uint32_t __attribute__((used, noinline))
write_txrate_power_offset_impl(uint32_t incoming_a0)
    __asm__("write_txrate_power_offset_impl");

static uint32_t write_txrate_power_offset_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const regs =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x180u);

    regs[0]  = 0x00000000u;
    regs[1]  = 0x11111111u;
    regs[2]  = 0x00000000u;
    regs[3]  = 0x11111111u;
    regs[4]  = 0x44445555u;
    regs[5]  = 0x22223333u;
    regs[6]  = 0x44445555u;
    regs[7]  = 0x22223333u;
    regs[8]  = 0xa666a666u;
    regs[9]  = 0xb777b777u;
    regs[10] = 0xc888c888u;
    regs[11] = 0xd999d999u;
    regs[12] = 0x76543210u;
    regs[13] = 0xfedcba98u;
    regs[14] = 0x76543210u;
    regs[15] = 0xfedcba98u;

    return incoming_a0;
}

__attribute__((naked, section(".iram1")))
uint32_t rom_write_txrate_power_offset(void)
{
    /* The original leaves a0 untouched. Forward it as the helper's argument. */
    __asm__("tail write_txrate_power_offset_impl");
}
