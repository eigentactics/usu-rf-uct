/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pm_beacon_timestamp_statistic(void);

uint32_t pm_beacon_misc_process(void)
{
    return pm_beacon_timestamp_statistic();
}
