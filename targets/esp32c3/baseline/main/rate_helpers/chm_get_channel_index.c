/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/scan.h"

uint8_t chm_get_channel_index(uint8_t channel)
{
    const uint8_t *scan = (const uint8_t *)g_scan;
    const uint8_t count = scan[offsetof(struct net80211_scan, nchans)];
    uint32_t table_address;

    memcpy(&table_address,
           scan + offsetof(struct net80211_scan, chan_list),
           sizeof table_address);
    const uint8_t *channels = (const uint8_t *)(uintptr_t)table_address;

    for (unsigned int i = 0; i < count; ++i) {
        if (channels[i] == channel)
            return (uint8_t)i;
    }

    return UINT8_MAX;
}
