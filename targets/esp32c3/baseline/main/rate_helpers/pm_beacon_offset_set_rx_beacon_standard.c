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

void pm_beacon_offset_set_rx_beacon_standard(uint8_t standard)
{
    double new_ratio = __extendsfdf2(__divsf3(__floatunsisf(standard), 100.0f));
    double old_ratio = __extendsfdf2(__divsf3(__floatunsisf(s_pm_beacon_offset_config.standard), 100.0f));

    wifi_log(6, 0x1000, 3, "std change: %.2f -> %.2f", old_ratio, new_ratio);
    s_pm_beacon_offset_config.standard = standard;
}
