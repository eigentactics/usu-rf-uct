/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/scan.h"

/*
 * Index 2 passes the retail bound check although only two slots exist;
 * see scan_add_probe_ssid(). Callers use slots 0 and 1.
 */
void scan_remove_probe_ssid(uint32_t index)
{
    if (index > 2u)
        return;

    volatile struct net80211_scan *scan = g_scan;
    scan->probe_ssid_mode[index] = NET80211_SCAN_PROBE_NONE;
    scan->probe_ssid[index].len = 0;
}
