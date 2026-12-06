/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

static uint32_t rom_phy_ant_init_impl(uint32_t incoming_a0)
    __attribute__((used, noinline, section(".iram1")));

static uint32_t rom_phy_ant_init_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const reg_11c =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x11cu);
    volatile uint32_t *const reg_030 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x30u);
    volatile uint32_t *const reg_120 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x120u);

    *reg_11c = *reg_11c & 0xffffe800u;
    *reg_030 = (*reg_030 & 0xfffc07ffu) | 0x0001a000u;
    *reg_120 = (*reg_120 & 0x00ff00ffu) | 0x1e001e00u;

    return incoming_a0;
}

__attribute__((naked, section(".iram1")))
uint32_t rom_phy_ant_init(void)
{
    /* The original leaves a0 unchanged. Pass it to the helper as-is. */
    __asm__("tail rom_phy_ant_init_impl");
}
