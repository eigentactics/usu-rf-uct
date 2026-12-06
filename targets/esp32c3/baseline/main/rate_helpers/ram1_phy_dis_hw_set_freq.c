/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

__attribute__((section(".iram1")))
uint32_t ram1_phy_dis_hw_set_freq(void)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc4u);

    *reg = *reg | 0x02000000u;

    /* The original tail call leaves ets_delay_us's final a0 unchanged. */
    register uint32_t a0 __asm__("a0") = 2u;
    __asm__ volatile (
        "call ets_delay_us"
        : "+r" (a0)
        :
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    return a0;
}
