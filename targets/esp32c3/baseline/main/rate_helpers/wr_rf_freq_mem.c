/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t wr_rf_freq_mem(uint32_t index, uint32_t data_addr)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + UINT32_C(0xc4));
    volatile uint32_t *const data_reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + UINT32_C(0x148));
    const uint32_t base = (index * UINT32_C(3)) & UINT32_C(0xff);

    for (uint32_t i = 0; i < UINT32_C(3); ++i) {
        uint32_t word = *(volatile uint32_t *)(uintptr_t)
            (data_addr + i * UINT32_C(4));

        uint32_t value = *control;
        *control = (value & ~UINT32_C(0xff)) |
                   ((base + i) & UINT32_C(0xff));
        *data_reg = word;

        value = *control;
        *control = value | UINT32_C(0x200);
        value = *control;
        *control = value & ~UINT32_C(0x200);
    }

    return base;
}
