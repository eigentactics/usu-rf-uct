/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/beacon_offset.h"

/* Soft-float helpers, called explicitly in retail order. */
extern float __floatunsisf(unsigned int);
extern float __divsf3(float, float);

float pm_beacon_offset_get_rx_beacon_success_rate(void)
{
    uint32_t lost = s_pm_beacon_offset.loss_count;
    uint32_t total = s_pm_beacon_offset.total_count;

    return __divsf3(__floatunsisf(total - lost), __floatunsisf(total));
}
