/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/beacon_offset.h"
#include "pp/pm.h"

/* RV32IMC soft-float helpers, called in the original order. */
extern float __floatunsisf(unsigned int);
extern float __floatsisf(int);
extern double __floatsidf(int);
extern double __extendsfdf2(float);
extern float __truncdfsf2(double);
extern float __divsf3(float, float);
extern float __mulsf3(float, float);
extern float __addsf3(float, float);
extern double __adddf3(double, double);
extern double __subdf3(double, double);
extern double __muldf3(double, double);
extern int __ltsf2(float, float);

void pm_beacon_offset_get_average(uint8_t first, uint8_t end,
                                 uint16_t *count, float *average)
{
    float offset = __floatunsisf(g_pm.beacon_duration);
    offset = __divsf3(offset, 1000.0f);

    float interval = __floatunsisf(g_pm.beacon_interval >> 10);
    double scaled_interval = __extendsfdf2(interval);
    scaled_interval = __muldf3(scaled_interval, 1.024);
    float limit = __truncdfsf2(scaled_interval);

    const uint16_t *const bins = s_pm_beacon_offset.samples;

    volatile uint16_t *running_count = count;
    float sum = 0.0f;

    for (int i = first; ; ++i) {
        uint16_t total = *running_count;
        if ((uint8_t)i >= end) {
            if (total != 0) {
                float divisor = __floatsisf(total);
                float mean = __divsf3(sum, divisor);
                double result = __extendsfdf2(mean);
                double origin = __floatsidf(first);
                origin = __muldf3(origin, 1.024);
                result = __subdf3(result, origin);
                *average = __truncdfsf2(result);
            }
            return;
        }

        uint16_t weight = bins[i];
        if (weight == 0)
            continue;

        *running_count = (uint16_t)(total + weight);

        double center = __floatsidf(i);
        center = __adddf3(center, 0.5);
        center = __muldf3(center, 1.024);
        double adjustment = __extendsfdf2(offset);
        center = __adddf3(center, adjustment);
        float value = __truncdfsf2(center);
        if (__ltsf2(limit, value) < 0)
            value = limit;

        float frequency = __floatsisf(weight);
        float contribution = __mulsf3(frequency, value);
        sum = __addsf3(sum, contribution);
    }
}
