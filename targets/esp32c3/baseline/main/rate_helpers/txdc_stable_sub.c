/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern void txdc_cal_v70(uint16_t *);
extern void txdc_delta_max(uint16_t *, uint16_t *);
extern int phy_printf(const char *, ...);
extern void ets_delay_us(uint32_t);

uint32_t txdc_stable_sub(void *mode, void *output)
{
    typedef void (*setup_fn)(void *, void *);
    typedef void (*configure_fn)(uint32_t, uint32_t);
    typedef uint32_t (*read_fn)(uint32_t, uint32_t);
    typedef void (*write_fn)(uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*finish_fn)(uint32_t);

    _Alignas(4) uint16_t delta[2];
    _Alignas(4) uint16_t maximum[2] = {0, 0};
    _Alignas(4) uint16_t sample[4];
    uint16_t base0 = 0;
    uint16_t base1 = 0;

    ((setup_fn)g_phyFuns[117])(mode, output);
    ((configure_fn)g_phyFuns[123])(15, 0);

    if (mode != 0) {
        void **table = g_phyFuns;
        write_fn write_reg = (write_fn)table[115];
        read_fn read_reg = (read_fn)table[116];
        uint32_t value = read_reg(1, 1);
        write_reg(1, 1, (uint16_t)(value | 2u));
    }

    for (int i = 0; i < 20; ++i) {
        txdc_cal_v70(sample);
        phy_printf("%d,%d,%d,%d,%d,%d\n", (int)(intptr_t)mode, i,
                   (int)sample[0], (int)sample[1],
                   (int)sample[2], (int)sample[3]);
        ets_delay_us(100);

        if (i == 0) {
            base0 = sample[0];
            base1 = sample[1];
        } else {
            delta[0] = (uint16_t)(sample[0] - base0);
            delta[1] = (uint16_t)(sample[1] - base1);
            txdc_delta_max(delta, maximum);
        }
    }

    uint32_t a0 = ((finish_fn)g_phyFuns[121])(0);
    uint32_t result = ((finish_fn)g_phyFuns[118])(a0);

    volatile uint16_t *out = output;
    out[0] = maximum[0];
    out[1] = maximum[1];
    return result;
}
