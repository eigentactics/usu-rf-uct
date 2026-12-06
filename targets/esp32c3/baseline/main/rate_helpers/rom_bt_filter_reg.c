/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

static uint32_t bt_filter_reg_impl(uint32_t incoming_a0)
    __asm__("rom_bt_filter_reg_impl") __attribute__((used, noinline));

static uint32_t bt_filter_reg_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const reg_6001104c =
        (volatile uint32_t *)(uintptr_t)(PHY_BTREG_BASE + 0x4cu);
    volatile uint32_t *const reg_60006100 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x100u);

    *reg_6001104c |= 0x00000010u;
    *reg_60006100 |= 0x00400000u;
    *reg_60006100 |= 0x02000000u;

    uint32_t value = *reg_60006100;
    *reg_60006100 = (value & 0xfe7fffffu) | 0x00800000u;

    return incoming_a0;
}

/* The original leaves a0 unchanged. Forward it as the helper's argument. */
__attribute__((naked))
uint32_t rom_bt_filter_reg(void)
{
    __asm__("tail rom_bt_filter_reg_impl");
}
