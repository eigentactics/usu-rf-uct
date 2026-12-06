/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern uint32_t txiq_set_reg(uint32_t value, uint32_t selector);
extern void txiq_get_mis_pwr(uint32_t selector, uint32_t setting,
                            uint32_t parameter, int16_t *first,
                            int16_t *second);

typedef int32_t (*txiq_check_fn)(int32_t);

static int32_t signed_byte(uint32_t value)
{
    return (int32_t)((value + 128u) & 255u) - 128;
}

static int32_t signed_halfword(uint32_t value)
{
    return (int32_t)((value + 32768u) & 65535u) - 32768;
}

/* Match RV32 arithmetic right shift, including for negative values. */
static int32_t shift_right(int32_t value, unsigned shift)
{
    int32_t divisor = (int32_t)(1u << shift);

    return value / divisor - (value % divisor < 0);
}

uint32_t txiq_cover(uint32_t setting, uint32_t parameter, uint32_t output)
{
    volatile uint8_t *out = (volatile uint8_t *)(uintptr_t)output;
    int32_t reduced = signed_byte(setting - 12u);
    uint32_t reduced_setting = reduced < 0 ? 0u : (uint32_t)reduced;
    uint32_t reg1 = 0;
    uint32_t reg0 = 0;
    int32_t sum1 = 0;
    int32_t sum0 = 0;
    int16_t first, second;

    for (unsigned i = 0; i < 7; ++i) {
        reg1 = txiq_set_reg(reg1, 1);
        reg0 = txiq_set_reg(reg0, 0);

        txiq_get_mis_pwr(1, reduced_setting, parameter, &first, &second);
        int32_t denominator = first < second ? first : second;
        if (denominator == 0)
            denominator = 1;
        out[0] = (uint8_t)shift_right(
            ((int32_t)second - first) * 2048 / denominator + 16, 5);

        txiq_get_mis_pwr(0, setting, parameter, &first, &second);
        denominator = signed_halfword((uint32_t)((int32_t)first + second));
        if (denominator == 0)
            denominator = 1;
        int32_t quotient = ((int32_t)first - second) * 4096 / denominator;
        uint8_t correction1 = out[0];
        uint8_t correction0 = (uint8_t)shift_right(quotient + 16, 5);
        out[1] = correction0;

        if (i < 3) {
            reg1 = (uint32_t)signed_byte(reg1 - correction1);
            reg0 = (uint32_t)signed_byte(reg0 - correction0);
        } else {
            sum1 = signed_byte((uint32_t)(sum1 + correction1));
            sum0 = signed_byte((uint32_t)(sum0 + correction0));

            txiq_check_fn check = (txiq_check_fn)g_phyFuns->abs_temp;
            if (check(signed_byte(correction1)) <= 1) {
                check = (txiq_check_fn)g_phyFuns->abs_temp;
                if (check(signed_byte(out[1])) <= 1)
                    break;
            }

            if (i == 6) {
                reg1 = (uint32_t)signed_byte(
                    reg1 - (uint32_t)shift_right(sum1 + 2, 2));
                reg0 = (uint32_t)signed_byte(
                    reg0 - (uint32_t)shift_right(sum0 + 2, 2));
            }
        }
    }

    (void)txiq_set_reg(reg1, 1);
    uint32_t result = txiq_set_reg(reg0, 0);
    out[1] = (uint8_t)reg0;
    out[0] = (uint8_t)reg1;
    return result;
}
