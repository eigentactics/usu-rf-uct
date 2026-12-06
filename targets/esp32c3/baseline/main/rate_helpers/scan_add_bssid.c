/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/scan.h"

void scan_add_bssid(const uint8_t *bssid)
{
    struct net80211_scan *scan = g_scan;

    memcpy(scan->bssid, bssid, sizeof scan->bssid);
    scan->bssid_set = 1;
}
