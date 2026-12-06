/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern int phy_printf(const char *, ...);
extern void ets_delay_us(uint32_t);

extern void chip_v7_set_chan(uint32_t, uint32_t);
extern void rfrx_sat_rst(uint32_t);
extern void rfrx_sat_rst_part_1(void) __asm__("rfrx_sat_rst.part.1");
extern void pbus_rx_dco_cal(uint32_t, void *, uint32_t, uint32_t, uint32_t);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern uint32_t get_rfrx_sat(void);

typedef uint32_t (*field_read_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);
typedef uint32_t (*field_write_fn)(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t, uint32_t);
typedef void (*no_arg_fn)(void);
typedef void (*one_arg_fn)(uint32_t);
typedef void (*three_arg_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*measure_fn)(uint32_t, uint32_t, uint32_t *);


static int32_t signed_low16(uint32_t value)
{
    value &= UINT32_C(0xffff);
    return (int32_t)(value ^ UINT32_C(0x8000)) - INT32_C(0x8000);
}

uint32_t rfrx_sat_check(uint32_t verbose)
{
    static const uint8_t fields[5][3] = {
        {7, 3, 0},
        {7, 7, 4},
        {8, 3, 0},
        {3, 3, 0},
        {5, 3, 0}
    };
    struct {
        uint8_t sat[4];
        uint32_t dco[2];
        uint32_t measurement[3];
    } work;
    uint32_t saved[5];
    int32_t attenuation = 80;

    work.sat[0] = 200;
    work.sat[1] = 200;
    work.sat[2] = 200;
    work.sat[3] = 200;

    chip_v7_set_chan(14, 0);
    for (unsigned i = 0; i < 5; ++i) {
        saved[i] = ((field_read_fn)g_phyFuns->i2c_read_mask)(
            107, 0, fields[i][0], fields[i][1], fields[i][2]);
    }
    for (unsigned i = 0; i < 5; ++i) {
        ((field_write_fn)g_phyFuns->i2c_write_mask)(
            107, 0, fields[i][0], fields[i][1], fields[i][2], 0);
    }

    ((no_arg_fn)g_phyFuns->pbus_debugmode)();
    ((one_arg_fn)g_phyFuns->pbus_xpd_rx_on)(0);
    ((one_arg_fn)g_phyFuns->loopback_mode_en)(1);
    rfrx_sat_rst(0);
    ((three_arg_fn)g_phyFuns->set_loopback_gain)(0, 464, 0);
    ((three_arg_fn)g_phyFuns->pbus_force_test)(1, 1, 0);
    ((three_arg_fn)g_phyFuns->pbus_force_test)(1, 1, 505);
    pbus_rx_dco_cal(4000, work.dco, 10, 0, 0);
    ((field_write_fn)g_phyFuns->i2c_write_mask)(100, 1, 8, 2, 0, 0);

    for (int iteration = 0; iteration < 20; ++iteration) {
        start_tx_tone_step(1, 64, (uint8_t)attenuation, 0, 0, 0);
        ((measure_fn)g_phyFuns->dc_iq_est)(1, 1024, work.measurement);

        if (verbose) {
            phy_printf("%d, atten=%d, %d, %d %d\n",
                       iteration, (int)attenuation,
                       (int32_t)work.measurement[0],
                       (int32_t)work.measurement[1],
                       (int32_t)work.measurement[2]);
        }

        uint32_t level = work.measurement[2];
        if (level - 33u <= 2u)
            break;

        attenuation = signed_low16((uint32_t)(uint16_t)attenuation
                                   - ((34u - level) << 2));
        if (attenuation < 120)
            attenuation = 120;
    }

    uint16_t upper = (uint16_t)(attenuation + 8);
    uint16_t stop = (uint16_t)(attenuation - 24);
    int dac = 20;

    for (; dac != 0; --dac) {
        uint16_t trial = upper;
        unsigned sample = 0;
        unsigned count = 0;
        int first_sat;

        ((field_write_fn)g_phyFuns->i2c_write_mask)(100, 1, 8, 7, 3, (uint8_t)dac);
        ets_delay_us(10);

        for (;;) {
            attenuation = signed_low16(trial);
            if (attenuation > 127)
                attenuation = 127;
            if (attenuation < 0)
                attenuation = 0;

            start_tx_tone_step(1, 64, (uint8_t)attenuation, 0, 0, 0);
            ets_delay_us(1);
            (void)get_rfrx_sat();
            work.sat[sample] = (uint8_t)get_rfrx_sat();

            first_sat = work.sat[0];
            if (first_sat != 0)
                break;
            ++sample;
            trial = (uint16_t)(trial - 8u);
            if (trial == stop)
                break;
        }

        start_tx_tone_step(0, 64, (uint8_t)attenuation, 0, 0, 0);
        for (unsigned i = 0; i < 4; ++i)
            count += work.sat[i] != 0;

        if (verbose) {
            phy_printf("dac=%d, atten=%d, sat=%d, %d, %d %d, num=%d\n",
                       dac, (int)attenuation, first_sat,
                       (int)work.sat[1], (int)work.sat[2],
                       (int)work.sat[3], (int)count);
        }
        if (count <= 2)
            break;
    }

    ((field_write_fn)g_phyFuns->i2c_write_mask)(100, 1, 8, 7, 3, (uint8_t)dac);
    rfrx_sat_rst_part_1();
    ((one_arg_fn)g_phyFuns->loopback_mode_en)(0);
    ((one_arg_fn)g_phyFuns->pbus_xpd_rx_on)(0);
    ((no_arg_fn)g_phyFuns->pbus_workmode)();

    for (unsigned i = 0; i < 4; ++i) {
        ((field_write_fn)g_phyFuns->i2c_write_mask)(
            107, 0, fields[i][0], fields[i][1], fields[i][2], saved[i]);
    }
    return ((field_write_fn)g_phyFuns->i2c_write_mask)(107, 0, 5, 3, 0, saved[4]);
}
