/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

static uint32_t rom_open_i2c_xpd_impl(uint32_t incoming_a0)
    __attribute__((used, noinline, section(".iram1")));

static uint32_t rom_open_i2c_xpd_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const ana_conf =
        (volatile uint32_t *)(uintptr_t)RTC_CNTL_ANA_CONF_REG;
    volatile uint32_t *const options0 =
        (volatile uint32_t *)(uintptr_t)RTC_CNTL_OPTIONS0_REG;

    /* Bit 29 has no soc/ name. */
    *ana_conf = *ana_conf | RTC_CNTL_PLL_I2C_PU | RTC_CNTL_CKGEN_I2C_PU | BIT(29) |
             RTC_CNTL_RFRX_PBUS_PU | RTC_CNTL_TXRF_I2C_PU;
    *options0 = *options0 | RTC_CNTL_BB_I2C_FORCE_PU;
    return incoming_a0;
}

__attribute__((naked, section(".iram1")))
uint32_t rom_open_i2c_xpd(void)
{
    /* The original leaves a0 unchanged. Pass it through as the return value. */
    __asm__("tail rom_open_i2c_xpd_impl");
}
