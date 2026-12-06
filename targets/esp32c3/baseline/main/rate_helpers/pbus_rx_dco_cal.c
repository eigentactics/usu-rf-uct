/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void ets_delay_us(uint32_t);
extern int phy_printf(const char *, ...);

typedef uint32_t (*dco_read_fn)(uint32_t, uint32_t);
typedef void (*dco_write_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*dco_sample_fn)(uint32_t, uint32_t, int32_t *);
typedef int32_t (*dco_metric_fn)(int32_t);

static const uint8_t dco_gain_coarse[] = {80, 71, 63, 56, 50, 44};

static unsigned dco_count_bits(uint32_t bits)
{
    unsigned count = 0;
    while (bits != 0) {
        count += bits & 1u;
        bits >>= 1;
    }
    return count;
}

static int32_t dco_metric(int32_t value)
{
    return ((dco_metric_fn)PHY_FUN(g_phyFuns, abs_temp))(value);
}

static int32_t dco_difference(int32_t a, int32_t b)
{
    return (int32_t)((uint32_t)a - (uint32_t)b);
}

static int32_t dco_scaled_sample(int32_t sample)
{
    return (int32_t)((uint32_t)sample * 3u) / 2;
}

static int32_t dco_adjust(int32_t setting, int32_t sample,
                          uint32_t multiplier, unsigned shift)
{
    int32_t product = (int32_t)((uint32_t)sample * multiplier);
    int32_t step = product >> (shift & 31u);
    return (int16_t)((uint32_t)setting - (uint32_t)step);
}

static int32_t dco_clamp(int32_t setting)
{
    if (setting < 0)
        return 0;
    if (setting > 1022)
        return 1022;
    return setting;
}

uint32_t pbus_rx_dco_cal(uint32_t selector, uint32_t settings_addr,
                        uint32_t delay_us, uint32_t stage_log,
                        uint32_t sample_log)
{
    uint16_t *settings = (uint16_t *)(uintptr_t)settings_addr;
    uint32_t gain = ((dco_read_fn)PHY_FUN(g_phyFuns, pbus_rd))(1, 2);
    unsigned low_count = dco_count_bits(gain & 15u);
    unsigned coarse_gain = low_count + dco_count_bits(gain & 48u);
    unsigned fine_gain = (uint8_t)(gain >> 6);
    unsigned second_shift = (low_count != 0 ? low_count + 5u : 4u) + 2u;
    int32_t sample[2];
    int32_t last;

    ((dco_write_fn)PHY_FUN(g_phyFuns, pbus_force_test))(2, 2, 256);
    ((dco_write_fn)PHY_FUN(g_phyFuns, pbus_force_test))(3, 2, 256);

    int32_t i_setting = (int16_t)((uint32_t)settings[0] * 2u);
    int32_t q_setting = (int16_t)((uint32_t)settings[1] * 2u);

    for (unsigned stage = 1; stage <= 2; ++stage, settings += 2) {
        unsigned limit = stage == 1 ? 12u : 4u;
        int32_t threshold = stage == 1 ? (coarse_gain > 2 ? 15 : 5)
                                       : (coarse_gain > 3 ? 5 : 2);
        int32_t previous_i, previous_q;
        unsigned iteration = 0;

        if (stage == 2)
            i_setting = q_setting = 512;

        for (; iteration < limit; ++iteration) {
            dco_write_fn write = (dco_write_fn)PHY_FUN(g_phyFuns, pbus_force_test);
            uint16_t i_code = (uint16_t)((i_setting + 1) >> 1);
            settings[0] = i_code;
            write(2, stage, i_code);

            write = (dco_write_fn)PHY_FUN(g_phyFuns, pbus_force_test);
            uint16_t q_code = (uint16_t)((q_setting + 1) >> 1);
            settings[1] = q_code;
            write(3, stage, q_code);

            ets_delay_us(delay_us);
            ((dco_sample_fn)PHY_FUN(g_phyFuns, dc_iq_est))(1, selector, sample);

            if (sample_log != 0) {
                phy_printf(" (%d,%d) ", (int)(int16_t)settings[0],
                           (int)(int16_t)settings[1]);
                phy_printf("%d,%d ", (int)sample[0], (int)sample[1]);
            }

            last = dco_metric(sample[0]);
            if (last <= threshold) {
                last = dco_metric(sample[1]);
                if (last <= threshold)
                    break;
            }

            int32_t i_sample = sample[0];
            if (iteration == 0) {
                previous_i = i_sample;
                previous_q = sample[1];
            }

            last = dco_metric(i_sample);
            if (stage == 1) {
                unsigned i_extra = 0;
                if (last > threshold) {
                    int32_t delta = dco_metric(
                        dco_difference(sample[0], previous_i));
                    last = dco_metric(dco_scaled_sample(sample[0]));
                    i_extra = last < delta;
                    i_setting = dco_adjust(i_setting, sample[0],
                                           6u * dco_gain_coarse[fine_gain],
                                           coarse_gain + 6u + i_extra + 2u);
                }

                last = dco_metric(sample[1]);
                if (last > threshold) {
                    /*
                     * The listing carries I's adjustment into Q: s5 is
                     * loaded at 0x198, can change at 0x1d0, and is not
                     * reloaded before Q's conditional increment at 0x236.
                     */
                    unsigned q_shift = coarse_gain + 6u + i_extra;
                    int32_t delta = dco_metric(
                        dco_difference(sample[1], previous_q));
                    last = dco_metric(dco_scaled_sample(sample[1]));
                    q_shift += last < delta;
                    q_setting = dco_adjust(q_setting, sample[1],
                                           6u * dco_gain_coarse[fine_gain],
                                           q_shift + 2u);
                }
            } else {
                if (last > threshold)
                    i_setting = dco_adjust(i_setting, sample[0], 280u,
                                           second_shift);

                last = dco_metric(sample[1]);
                if (last > threshold)
                    q_setting = dco_adjust(q_setting, sample[1], 280u,
                                           second_shift);
            }

            i_setting = dco_clamp(i_setting);
            q_setting = dco_clamp(q_setting);
            previous_i = sample[0];
            previous_q = sample[1];
        }

        if (stage_log != 0)
            last = phy_printf("stage %d: CGAIN=%d FGAIN=%d, (%d,%d) %d; ",
                              (int)stage, (int)coarse_gain, (int)fine_gain,
                              (int)sample[0], (int)sample[1], (int)iteration);
        if (sample_log != 0)
            last = phy_printf("\n");
    }

    if (stage_log != 0)
        last = phy_printf("\n");

    return (uint32_t)last;
}
