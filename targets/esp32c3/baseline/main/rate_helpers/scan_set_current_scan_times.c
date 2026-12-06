/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/scan.h"

/*
 * Apply wifi_scan_config_t.scan_time and home_chan_dwell_time to the next
 * scan. Zero times keep the defaults; times are capped at 1500 ms and the
 * dwell time is clamped to 30..150 ms.
 */
void scan_set_current_scan_times(const uint32_t *times, uint8_t home_time)
{
    const uint32_t requested_max = times[1];
    const uint32_t requested_min = times[0];
    uint32_t max_time = app_scan_params.active_max;
    const uint32_t requested_passive = times[2];
    uint32_t min_time = app_scan_params.active_min;

    if (requested_max != 0)
        max_time = requested_max > 1500u ? 1500u : requested_max;

    if (requested_min != 0) {
        if (requested_min < max_time)
            min_time = requested_min;
        else if (requested_min > 1500u && requested_max == 1500u)
            min_time = 1500u;
    }

    struct net80211_scan *scan = g_scan;
    scan->active_max = max_time;
    scan->active_min = min_time;

    if (requested_passive != 0)
        scan->passive = requested_passive > 1500u ? 1500u : requested_passive;

    if (home_time >= 30u)
        scan->home_chan_dwell_time = home_time > 150u ? 150u : home_time;
}
