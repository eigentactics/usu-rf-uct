/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/scan.h"

void scan_set_act_duration(uint32_t min_time, uint32_t max_time)
{
    struct net80211_scan *scan = g_scan;

    scan->active_min = min_time;
    scan->active_max = max_time;
}
