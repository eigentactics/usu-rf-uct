/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "net80211/ic.h"

int wifi_set_rssi_threshold(void *arg)
{
    uint32_t threshold;
    memcpy(&threshold, (const uint8_t *)arg + 12, sizeof threshold);
    g_ic.rssi_threshold = threshold;
    return 0;
}
