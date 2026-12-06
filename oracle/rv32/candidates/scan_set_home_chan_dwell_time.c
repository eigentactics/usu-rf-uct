/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *g_scan;

void scan_set_home_chan_dwell_time(uint8_t dwell_time)
{
    g_scan[280] = dwell_time;
}
