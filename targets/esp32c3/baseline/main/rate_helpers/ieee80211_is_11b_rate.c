/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int ieee80211_is_11b_rate(uint8_t rate)
{
    return rate >> 7;
}
