/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

uint32_t pll_cap_print(void)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc4u);
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc0u);
    int result;

    for (uint32_t i = 0; i < 85u; ++i) {
        uint32_t value = *control;
        *control = (value & UINT32_C(0xffffff00)) | (3u * i);

        value = *status;
        uint32_t cap = ((value >> 4) & 0x100u) | (value & 0xffu);
        result = phy_printf("chan=%d, pll_cap=%d\n", i, cap);
    }

    return (uint32_t)result;
}
