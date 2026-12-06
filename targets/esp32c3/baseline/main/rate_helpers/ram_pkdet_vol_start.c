/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

uint32_t ram_pkdet_vol_start(void)
{
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x5c);
    volatile uint32_t *const status = (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x50);

    *control |= UINT32_C(0x00200000);
    *control |= UINT32_C(0x00080000);

    while (((*status >> 24) & UINT32_C(7)) != UINT32_C(7)) {
    }

    *status &= ~UINT32_C(2);
    *status |= UINT32_C(2);
    ets_delay_us(10);

    while (((*status >> 24) & UINT32_C(7)) != UINT32_C(7)) {
    }

    *control &= ~UINT32_C(0x00200000);
    *control &= ~UINT32_C(0x00080000);

    /* The original leaves a0 at the value left by ets_delay_us. */
    {
        register uint32_t result __asm__("a0");
        __asm__ volatile ("" : "=r"(result));
        return result;
    }
}
