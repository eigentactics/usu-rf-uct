/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

static uint32_t btbb_wifi_bb_cfg2_impl(uint32_t incoming_a0)
    __asm__("btbb_wifi_bb_cfg2_impl")
    __attribute__((used, noinline, section(".iram1")));

static uint32_t btbb_wifi_bb_cfg2_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)SYSCON_WIFI_BB_CFG_2_REG;

    *reg = *reg | 0x000f000bu;
    return incoming_a0;
}

__attribute__((naked, section(".iram1")))
uint32_t btbb_wifi_bb_cfg2(void)
{
    /* The original leaves a0 unchanged. Pass it as the helper's argument. */
    __asm__("tail btbb_wifi_bb_cfg2_impl");
}
