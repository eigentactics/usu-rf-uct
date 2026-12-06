/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/scan.h"

/* Apply the default scan times (app_scan_params) to the next scan. */
void scan_set_global_scan_times(void)
{
    struct net80211_scan *scan = g_scan;
    uint32_t active_max = app_scan_params.active_max;
    uint32_t active_min = app_scan_params.active_min;

    scan->active_max = active_max;

    uint32_t passive = app_scan_params.passive;
    uint8_t home_chan_dwell_time = app_scan_params.home_chan_dwell_time;

    scan->active_min = active_min;
    scan->passive = passive;
    scan->home_chan_dwell_time = home_chan_dwell_time;
}
