/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_param.h"

extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern uint32_t get_tone_sar_dout(uint32_t);

uint32_t pwdet_ref_code(uint32_t input)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x5cu);
    const uint32_t mask = 0xffff0000u;

    start_tx_tone_step(1u, 128u, input & 0xffu, 0u, 0u, 0u);

    uint32_t bits = *reg;
    *reg = bits & mask;

    uint32_t sample = get_tone_sar_dout(4u);
    bits = *reg;
    *(volatile uint16_t *)&phy_param.sar_dc_code = (uint16_t)sample;
    *reg = (bits & mask) | 0x5555u;

    sample = get_tone_sar_dout(4u);
    bits = *reg;
    *(volatile uint16_t *)&phy_param.sar_ref_code = (uint16_t)sample;
    *reg = (bits & mask) | 0xaaaau;

    return sample;
}
