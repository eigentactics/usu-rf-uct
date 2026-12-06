/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

uint32_t pwdet_tone_start(void)
{
    volatile uint32_t *const tone = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x40u);
    volatile uint32_t *const detector = (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x50u);

    *tone |= UINT32_C(0x00040000);
    ets_delay_us(1);

    *detector &= ~UINT32_C(2);
    *detector |= UINT32_C(2);

    /* The original returns whatever the second delay call leaves in a0. */
    register uint32_t result __asm__("a0") = 2;
    __asm__ volatile (
        "call ets_delay_us"
        : "+r"(result)
        :
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    while (((*detector >> 24) & UINT32_C(7)) != UINT32_C(7)) {
    }

    *tone &= ~UINT32_C(0x00040000);
    return result;
}
