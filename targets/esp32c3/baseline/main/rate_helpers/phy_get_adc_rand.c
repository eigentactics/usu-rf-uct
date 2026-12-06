/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_param.h"

extern uint32_t set_adc_rand(uint32_t enable);

uint32_t phy_get_adc_rand(void);

/*
 * Despite the supplied void prototype, the original consumes the incoming
 * value in a0. Use a separate C identifier to preserve that register-level
 * behavior under the original linker symbol. A void-prototype caller does
 * not guarantee any particular value in a0.
 */
uint32_t phy_get_adc_rand_impl(uint32_t enable) __asm__("phy_get_adc_rand");

uint32_t phy_get_adc_rand_impl(uint32_t enable)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)RTC_CNTL_ANA_CONF_REG;
    volatile uint32_t *const saved = &phy_param.ana_conf_saved;

    if (enable != 0)
        *saved = *reg;

    uint32_t result = set_adc_rand(enable);

    if (enable == 0)
        *reg = *saved;

    return result;
}
