/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void rfcal_rxiq(uint32_t, uint32_t, uint32_t, int8_t *, uint32_t);
extern int phy_printf(const char *, ...);

typedef int32_t (*rxiq_metric_fn)(int32_t);

static int32_t rxiq_clamp(int32_t value)
{
    if (value < -31)
        return -31;
    if (value > 31)
        return 31;
    return value;
}

uint32_t get_rfcal_rxiq_data(uint32_t arg0, uint32_t arg1, uint32_t debug)
{
    _Alignas(uint32_t) int8_t sample[16];
    int32_t prev_i = 0, prev_q = 0;
    int32_t sum_i = 0, sum_q = 0;
    int32_t i, q;

    for (int n = 0; ; ++n) {
        rfcal_rxiq(14, arg0, arg1, sample, debug);
        if (debug != 0)
            phy_printf("%d_%d_%d\n", n, (int)sample[0], (int)sample[1]);

        if (n != 0 &&
            ((rxiq_metric_fn)g_phyFuns->abs_temp)(prev_i - sample[0]) <= 1 &&
            ((rxiq_metric_fn)g_phyFuns->abs_temp)(prev_q - sample[1]) <= 1) {
            i = (prev_i + sample[0] + 1) >> 1;
            q = (prev_q + sample[1] + 1) >> 1;
            break;
        }

        prev_i = sample[0];
        prev_q = sample[1];
        sum_i += prev_i;
        sum_q += prev_q;

        if (n == 3) {
            i = (sum_i + 2) >> 2;
            q = (sum_q + 2) >> 2;
            break;
        }
    }

    return (((uint32_t)rxiq_clamp(i) & 0x3fu) << 6) |
           ((uint32_t)rxiq_clamp(q) & 0x3fu);
}
