/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

extern uint32_t txtone_linear_pwr(void);

uint32_t txiq_get_mis_pwr(uint32_t mode, uint32_t offset, uint32_t phase,
                         uint32_t first_out, uint32_t second_out)
{
    volatile uint32_t *const reg40 = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x40u);
    volatile uint32_t *const reg50 = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x50u);

    /* The low-28-bit mask discards the sign fill from the original srai. */
    uint32_t config = (((0u - offset) << 10) & 0x0003fc00u)
                    | (phase >> 2)
                    | (mode << 26)
                    | 0x002c0000u;
    uint32_t old = *reg40;
    *reg40 = (old & 0xf0000000u) | (config & 0x0fffffffu);

    old = *reg50;
    *reg50 = (old & 0xfffffffcu) | (phase & 3u);

    ets_delay_us(2u);
    uint32_t power = txtone_linear_pwr();
    *(volatile uint16_t *)(uintptr_t)first_out = (uint16_t)power;

    config = (((~mode & 1u) | (mode << 3)) << 24) & 0x0f000000u;
    old = *reg40;
    *reg40 = (old & 0xf0ffffffu) | config;

    ets_delay_us(2u);
    power = txtone_linear_pwr();
    *(volatile uint16_t *)(uintptr_t)second_out = (uint16_t)power;
    return power;
}
