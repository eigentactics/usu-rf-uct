/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/beacon_offset.h"

extern void wifi_log(int, int, int, const char *, ...);

/* Soft-float helpers, called explicitly in retail order. */
extern float __floatunsisf(unsigned int);
extern float __divsf3(float, float);
extern double __extendsfdf2(float);

/* config is a wifi_beacon_offset_config_t (esp_private/wifi_types.h). */
void pm_beacon_offset_configure(void *config)
{
    const volatile struct pm_beacon_offset_config *src = config;
    volatile struct pm_beacon_offset_config *dst = &s_pm_beacon_offset_config;

    uint16_t period = src->sample_period;
    dst->sample_period = period;
    if (period == 0)
        return;

    uint8_t resample = src->resample_period;
    uint8_t difference = src->difference;
    uint8_t standard = src->standard;

    dst->resample_period = resample;
    dst->difference = difference;
    dst->standard = standard;

    double standard_ratio = __extendsfdf2(__divsf3(__floatunsisf(standard), 100.0f));
    double difference_ratio = __extendsfdf2(__divsf3(__floatunsisf(difference), 100.0f));

    wifi_log(6, 4096, 3, "beacon offset period: %lu, resample period: %u, standard: %.2f, difference: %.2f",
             (unsigned int)period, (unsigned int)resample, standard_ratio, difference_ratio);
}
