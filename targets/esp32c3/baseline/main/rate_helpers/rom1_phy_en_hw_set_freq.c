/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t rom1_phy_en_hw_set_freq(void);

/* The ROM leaves a0 unchanged. Model its entry value as an ABI argument
   while retaining the public symbol and its void-parameter declaration. */
uint32_t rom1_phy_en_hw_set_freq_impl(uint32_t entry_a0)
    __asm__("rom1_phy_en_hw_set_freq") __attribute__((section(".iram1")));

uint32_t rom1_phy_en_hw_set_freq_impl(uint32_t entry_a0)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + UINT32_C(0xc4));
    uint32_t value = *reg;
    *reg = value & UINT32_C(0xfdffffff);
    return entry_a0;
}
