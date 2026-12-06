/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t chm_check_channel_is_valid(uint32_t);
extern uint32_t ieee80211_regdomain_chan_in_range(uint32_t);

uint32_t ieee80211_regdomain_check_channel(uint32_t channel)
{
    if (chm_check_channel_is_valid(channel) == 0u)
        return 0u;

    return ieee80211_regdomain_chan_in_range(channel) & 1u;
}
