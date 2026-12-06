/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

extern void ets_delay_us(uint32_t);

typedef uint32_t (*txdc_set_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t txdc_set(uint32_t channel, uint32_t mode, uint32_t value)
{
    return ((txdc_set_fn)g_phyFuns->pbus_force_test)(channel, mode, value);
}

static uint32_t txdc_adjust(uint32_t value, uint32_t step, uint32_t decrease)
{
    if (decrease)
        return value < step ? 0u : value - step;

    value += step;
    return value > 511u ? 511u : value;
}

uint32_t txdc_cal_v70(uint32_t output_addr)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x4cu);
    uint32_t result = 0;

    txdc_set(2, 2, 256);
    txdc_set(3, 2, 256);

    for (uint32_t mode = 1; mode <= 2; ++mode) {
        uint32_t ch2 = 256, ch3 = 256;
        uint32_t sum2 = 0, sum3 = 0;
        uint32_t step = 124;

        for (uint32_t i = 0; i < 12; ++i) {
            txdc_set(3, mode, ch3);
            txdc_set(2, mode, ch2);
            ets_delay_us(2);

            *reg = (*reg & 0xff000000u) | 0x00113cf1u;
            *reg = (*reg & 0xff000000u) | 0x00113cf3u;

            while ((*reg & 0x01000000u) == 0) {
            }

            uint32_t status2 = *reg;
            uint32_t status3 = *reg;

            ch2 = txdc_adjust(ch2, step, status2 & 0x80000000u);
            ch3 = txdc_adjust(ch3, step, status3 & 0x40000000u);
            step = step == 2 ? 1u : (step >> 1) + 1u;

            if (i >= 8) {
                sum2 += ch2;
                sum3 += ch3;
            }
        }

        uint32_t avg3 = (sum3 + 2u) >> 2;
        uint32_t avg2 = (sum2 + 2u) >> 2;
        txdc_set(3, mode, avg3);
        result = txdc_set(2, mode, avg2);

        *(uint16_t *)(uintptr_t)output_addr = (uint16_t)avg2;
        *(uint16_t *)(uintptr_t)(output_addr + 2u) = (uint16_t)avg3;
        output_addr += 4u;
    }

    *reg = (*reg & 0xff000000u) | 0x00113cf0u;
    return result;
}
