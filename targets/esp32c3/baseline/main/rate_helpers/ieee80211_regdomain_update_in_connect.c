/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int ieee80211_regdomain_update(uint8_t *, const uint8_t *);

int ieee80211_regdomain_update_in_connect(uint8_t *state, const uint8_t *country)
{
    return ieee80211_regdomain_update(state + 684, country);
}
