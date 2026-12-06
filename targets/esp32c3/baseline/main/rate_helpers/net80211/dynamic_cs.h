/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef NET80211_DYNAMIC_CS_H
#define NET80211_DYNAMIC_CS_H

#include <stdint.h>

/* Layout of the 12-byte carrier-sense state kept by ieee80211_sta.o. */
enum net80211_dynamic_cs_offset {
    NET80211_DYNAMIC_CS_LOWER = 0,
    NET80211_DYNAMIC_CS_UPPER = 1,
    NET80211_DYNAMIC_CS_AVERAGE = 2,
    NET80211_DYNAMIC_CS_MARGIN = 3,
    NET80211_DYNAMIC_CS_LAST_UPDATE = 4,
    NET80211_DYNAMIC_CS_CURRENT = 8,
    NET80211_DYNAMIC_CS_SIZE = 12,
};

enum {
    NET80211_DYNAMIC_CS_DEFAULT_LOWER = -99,
    NET80211_DYNAMIC_CS_DEFAULT_UPPER = -65,
    NET80211_DYNAMIC_CS_DEFAULT_MARGIN = 15,
};

#define NET80211_DYNAMIC_CS_UPDATE_TICKS 1000000u

extern uint8_t g_dynamic_cs[NET80211_DYNAMIC_CS_SIZE];

#endif
