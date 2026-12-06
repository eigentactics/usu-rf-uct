/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void ets_delay_us(uint32_t);
extern void rxdc_est_min_new(uint32_t, uint32_t, uint32_t *);

typedef uint32_t (*pbus_read_fn)(uint32_t, uint32_t);
typedef uint32_t (*pbus_write_fn)(uint32_t, uint32_t, uint32_t);
typedef int32_t (*magnitude_fn)(int32_t);
typedef int32_t (*limit_fn)(int32_t, int32_t, int32_t);

static uint32_t pbus_read(uint32_t bank, uint32_t reg)
{
    return ((pbus_read_fn)g_phyFuns->pbus_rd)(bank, reg);
}

static uint32_t pbus_write(uint32_t bank, uint32_t reg, uint32_t value)
{
    return ((pbus_write_fn)g_phyFuns->pbus_force_test)(bank, reg, value);
}

static int32_t magnitude(int32_t value)
{
    return ((magnitude_fn)g_phyFuns->abs_temp)(value);
}

static int16_t limit_step(int16_t step)
{
    return (int16_t)((limit_fn)g_phyFuns->get_data_sat)(step, 5, -5);
}

static int16_t clamp_code(int16_t code)
{
    if (code < 0)
        return 0;
    if (code > 511)
        return 511;
    return code;
}

static int16_t fallback_step(uint32_t baseline, volatile uint32_t *sample,
                             unsigned shift)
{
    if (magnitude((int32_t)baseline) > 49)
        return (int16_t)((int32_t)baseline >> shift);

    int32_t value = (int32_t)*sample;
    return (int16_t)((value > 0) - (value < 0));
}

uint32_t pbus_rx_dco_cal_1step_new(uint32_t mode, uint32_t path,
                                  uint32_t est_arg, uint32_t codes_addr,
                                  uint32_t samples_addr, uint32_t status_addr)
{
    volatile int16_t *codes = (volatile int16_t *)(uintptr_t)codes_addr;
    volatile uint32_t *samples = (volatile uint32_t *)(uintptr_t)samples_addr;
    volatile uint8_t *status = (volatile uint8_t *)(uintptr_t)status_addr;
    uint32_t estimates[6] = {0};

    const int single = path == 1;
    const uint32_t reg = single ? 2u : 1u;
    const unsigned iterations = single ? 8u : 16u;
    int16_t code_i = codes[0];
    int16_t code_q = codes[1];

    uint32_t mask = (uint8_t)pbus_read(1, 2);
    uint32_t saved = pbus_read(0, 1);
    unsigned count = 0;
    for (unsigned bit = 0; bit < 6; ++bit)
        count += (mask >> bit) & 1u;

    int32_t threshold = single ? (count > 2 ? (int32_t)count - 1 : 1)
                               : (mode != 0 ? 6 : 1);
    *status = 0;

    for (unsigned iter = 0; iter < iterations; ++iter) {
        unsigned shift;
        int32_t quality;

        codes[0] = code_i;
        codes[1] = code_q;
        pbus_write(2, reg, (uint16_t)code_i);
        pbus_write(3, reg, (uint16_t)codes[1]);

        if (single) {
            ets_delay_us(10);
            rxdc_est_min_new(est_arg, 1, (uint32_t *)(uintptr_t)samples_addr);
            quality = (int32_t)samples[2];
            shift = count != 0 ? count - 1 : 0;
        } else {
            pbus_write(1, 2, 0);
            ets_delay_us(10);
            rxdc_est_min_new(est_arg, 1, estimates);

            pbus_write(1, 2, 32);
            ets_delay_us(10);
            rxdc_est_min_new(est_arg, 1, estimates + 3);

            uint32_t diff_i = estimates[3] - estimates[0];
            samples[0] = diff_i;
            samples[1] = estimates[4] - estimates[1];
            quality = (int32_t)estimates[5];
            if (quality < (int32_t)estimates[2])
                quality = (int32_t)estimates[2];

            shift = mode != 0 ? 3u : (unsigned)(magnitude((int32_t)diff_i) < 5);
        }

        int16_t step_i = 0;
        int16_t step_q = 0;

        if (magnitude((int32_t)samples[0]) >= threshold)
            step_i = (int16_t)((int32_t)samples[0] >> shift);
        if (magnitude((int32_t)samples[1]) >= threshold)
            step_q = (int16_t)((int32_t)samples[1] >> shift);

        if (step_i == 0)
            step_i = fallback_step(estimates[0], &samples[0], shift);
        if (step_q == 0)
            step_q = fallback_step(estimates[1], &samples[1], shift);

        if (!single) {
            if (quality > 44) {
                step_i = 0;
                step_q = 0;
            } else if (magnitude((int32_t)samples[0]) <= 9) {
                (void)magnitude((int32_t)samples[1]);
            }

            if (saved > 436u) {
                step_i = limit_step(step_i);
                step_q = limit_step(step_q);
            }
        }

        if (magnitude((int32_t)samples[0]) <= threshold &&
            magnitude((int32_t)samples[1]) <= threshold &&
            quality <= 45) {
            *status = 1;
            break;
        }

        if (magnitude((int32_t)samples[0]) > threshold)
            code_i = (int16_t)((int32_t)(uint16_t)code_i - step_i);
        if (magnitude((int32_t)samples[1]) > threshold)
            code_q = (int16_t)((int32_t)code_q - step_q);

        code_i = clamp_code(code_i);
        code_q = clamp_code(code_q);
    }

    int16_t code = codes[0];
    if (code < 0 || code > 511)
        codes[0] = clamp_code(code);

    code = codes[1];
    if (code < 0 || code > 511)
        codes[1] = clamp_code(code);

    pbus_write(2, reg, (uint16_t)codes[0]);
    return pbus_write(3, reg, (uint16_t)codes[1]);
}
