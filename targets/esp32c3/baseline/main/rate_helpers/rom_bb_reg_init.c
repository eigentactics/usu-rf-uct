/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

static uint32_t rom_bb_reg_init_impl(uint32_t incoming_a0)
    __asm__("rom_bb_reg_init_impl") __attribute__((used, noinline));

static uint32_t rom_bb_reg_init_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const reg_cc48 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_NRX_BASE + 0x48u);
    volatile uint32_t *const reg_c400 =
        (volatile uint32_t *)(uintptr_t)(uint32_t)PHY_BBTX_BASE;

    *reg_cc48 = 0x170433afu;
    uint32_t value = *reg_c400;
    *reg_c400 = value | 0x00006000u;

    return incoming_a0;
}

__attribute__((naked))
uint32_t rom_bb_reg_init(void)
{
    /* The original leaves a0 unchanged. Pass it to the helper as-is. */
    __asm__("tail rom_bb_reg_init_impl");
}
