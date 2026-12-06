/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/frame.h"

uint8_t *ieee80211_add_rates(uint8_t *dst, const uint8_t *rates)
{
    uint8_t count = rates[0];

    if (count == 0)
        return dst;
    if (count > 8)
        count = 8;

    dst[0] = IEEE80211_ELEMID_RATES;
    dst[1] = count;
    memcpy(dst + 2, rates + 1, count);

    return dst + 2 + count;
}
