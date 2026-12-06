/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include "pp/beacon_offset.h"
#include "pp/pm.h"

extern float __floatunsisf(unsigned int);
extern float __floatsisf(int);
extern float __addsf3(float, float);
extern float __subsf3(float, float);
extern float __mulsf3(float, float);
extern float __divsf3(float, float);
extern int __ltsf2(float, float);
extern int __gtsf2(float, float);
extern double __extendsfdf2(float);
extern double __muldf3(double, double);
extern double __adddf3(double, double);
extern float __truncdfsf2(double);

void pm_beacon_offset_get_expect(uint8_t first, uint8_t last,
                                 float average_input, float scale,
                                 struct pm_beacon_offset_params *params)
{
    const float limit_input = params->interval;
    uint16_t count = 0;
    float average = 0.0f;

    (void)average_input;
    pm_beacon_offset_get_average(first, last, &count, &average);

    if (count == 0) {
        params->score = 0.0f;
        return;
    }

    float count_f = __floatunsisf(count);
    const uint16_t configured_count = s_pm_beacon_offset_config.sample_period;
    float configured_f = __floatunsisf(configured_count);
    float weight = __divsf3(count_f, configured_f);
    weight = __mulsf3(weight, scale);

    float sample_average = average;
    uint8_t span = (uint8_t)(last - first);
    float expected = sample_average;

    if (__ltsf2(weight, 1.0f) < 0) {
        float interval_f = __floatunsisf(g_pm.beacon_duration);
        float base_f = __divsf3(interval_f, 1000.0f);
        double base = __extendsfdf2(base_f);
        float span_f = __floatunsisf(span);
        double span_d = __extendsfdf2(span_f);
        double span_offset = __muldf3(span_d, 1.024);
        float limit = __truncdfsf2(__adddf3(base, span_offset));

        float first_f = __floatsisf(first);
        float remaining = __subsf3(limit_input, first_f);
        double remaining_d = __extendsfdf2(remaining);
        float ceiling = __truncdfsf2(__muldf3(remaining_d, 1.024));
        if (__gtsf2(limit, ceiling) > 0)
            limit = ceiling;

        const int16_t steps = g_pm.beacon_monitor_loss_threshold;

        float decay = 1.0f;
        float next_decay;
        for (int i = 0; ; ++i) {
            float factor = __subsf3(1.0f, weight);
            next_decay = __mulsf3(factor, decay);
            if (i >= steps)
                break;
            decay = next_decay;
        }

        float previous = params->initial_expected;
        float delta = __subsf3(previous, sample_average);
        float residual = __mulsf3(delta, decay);
        float shifted_average = __subsf3(sample_average, limit);
        float offset = __addsf3(residual, shifted_average);

        float gain = __subsf3(1.0f, next_decay);
        float correction = __mulsf3(gain, limit);
        correction = __divsf3(correction, weight);
        expected = __addsf3(correction, offset);
    }

    params->expected = expected;
    params->probability = weight;
    params->average = sample_average;
    params->first_bin = first;
    params->bin_count = span;
    params->sample_count = count;
    params->score = __divsf3(expected, weight);
}
