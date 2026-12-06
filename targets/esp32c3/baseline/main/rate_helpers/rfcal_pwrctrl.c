/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern uint32_t stop_tx_tone(uint32_t);
extern uint32_t get_power_db(uint32_t);
extern int32_t get_tone_sar_dout(uint32_t);

static int32_t sign_extend_byte(uint32_t value)
{
    return (int32_t)((value & 0xffu) ^ 0x80u) - 0x80;
}

static int32_t sign_extend_halfword(uint32_t value)
{
    return (int32_t)((value & 0xffffu) ^ 0x8000u) - 0x8000;
}

static int32_t floor_div(int32_t value, int32_t divisor)
{
    return value < 0 ? -1 - (-1 - value) / divisor : value / divisor;
}

uint32_t rfcal_pwrctrl(uint32_t tone, uint32_t targets_addr, uint32_t count,
                      uint32_t attenuation_base, uint32_t results_addr,
                      uint32_t detector, uint32_t attenuation, uint32_t debug)
{
    const uint8_t *targets = (const uint8_t *)(uintptr_t)targets_addr;
    uint8_t *results = (uint8_t *)(uintptr_t)results_addr;
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x40u);
    const uint32_t last = count - 1u;
    int32_t correction = 0;

    for (int32_t i = sign_extend_byte(last); i >= 0; --i) {
        const int32_t target = targets[i];
        int32_t previous_error = 2;

        if (last <= INT32_MAX && (uint32_t)i < last)
            correction = target - (int32_t)targets[i + 1];

        for (int32_t attempt = 0; attempt < 10; ++attempt) {
            int32_t step = sign_extend_byte(0u - (uint32_t)correction);
            if (step > 20)
                step = 20;

            const int32_t raw =
                sign_extend_halfword(attenuation - (uint32_t)step);
            attenuation = raw < 0 ? 0u : raw > 100 ? 100u : (uint32_t)raw;

            start_tx_tone_step(1u, tone, attenuation, 0u, 0u, 0u);
            *reg = *reg & 0xfffbffffu;

            const uint32_t first = get_power_db(detector);
            const uint32_t second = get_power_db(detector);
            const int32_t measured =
                floor_div(sign_extend_halfword(first + second) + 4, 8);
            int32_t error = measured - target;
            if (error > 24)
                error = 24;
            else if (error < -24)
                error = -24;

            if (debug != 0u) {
                const int32_t sar = get_tone_sar_dout(1u);
                phy_printf("i=%02d  acc=%03d  tgt=%03d  err=%03d  ser=%03d att=%03d %d\n",
                           attempt, measured, target, error, correction,
                           (int32_t)attenuation, sar);
            }

            if ((error == 0 && attempt != 0) ||
                (error == -1 && previous_error == 1) ||
                previous_error == 0)
                break;

            if (raw <= 0 && error < 0) {
                attenuation = 0u;
                break;
            }
            if (raw >= 100 && error > 0) {
                attenuation = 100u;
                break;
            }

            if (error >= -2 && error <= 2)
                correction = error > 0 ? 1 : -1;
            else
                correction = error - floor_div(error, 4);
            previous_error = error;
        }

        const int32_t result = sign_extend_byte(attenuation - attenuation_base);
        results[i] = (uint8_t)(result < -24 ? -24 : result);
    }

    return stop_tx_tone(1u);
}
