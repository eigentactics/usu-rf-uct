/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern int32_t get_power_db(uint32_t);
extern int phy_printf(const char *, ...);

typedef int32_t (*atten_limit_fn)(int32_t, int32_t, int32_t);

static int32_t sign_extend_16(uint32_t value)
{
    return (int32_t)((value & UINT32_C(0xffff)) ^ UINT32_C(0x8000))
           - INT32_C(0x8000);
}

uint32_t get_power_atten(uint32_t tone, uint32_t atten, uint32_t target,
                         uint32_t measurement, uint32_t debug)
{
    uint32_t previous_atten = 0;
    int32_t previous_power = 0;

    for (int step = 0; step < 6; ++step) {
        start_tx_tone_step(1, tone, atten & UINT32_C(0xff), 0, 0, 0);

        /* Only bits 2 through 17 of the reading survive the shift and narrowing. */
        int32_t power = sign_extend_16((uint32_t)get_power_db(measurement) >> 2);
        int32_t error = sign_extend_16((uint32_t)power - target);

        if (step != 0 && (int32_t)previous_atten < (int32_t)atten &&
            previous_power < power) {
            atten = (uint32_t)sign_extend_16(previous_atten - UINT32_C(20));
        }

        if (debug != 0) {
            phy_printf("%d, atten=%d, pwr=%d, %d, %d\n",
                       step, (int)(int32_t)atten, (int)power,
                       (int)(int32_t)target, (int)error);
        }

        if (error >= -3 && error <= 3)
            return atten;

        atten_limit_fn limit = (atten_limit_fn)g_phyFuns->get_data_sat;
        int32_t adjustment = sign_extend_16((uint32_t)limit(error, 20, -20));
        if (adjustment <= 0)
            adjustment = (adjustment * 3) / 4;

        int32_t next = sign_extend_16(atten + (uint32_t)adjustment);
        if (next < 0)
            return 0;
        if (next > 120)
            return 120;

        previous_atten = atten;
        previous_power = power;
        atten = (uint32_t)next;
    }

    return atten;
}
