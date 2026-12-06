/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t chm_get_band_from_chan(uint32_t);
extern uint32_t ieee80211_regdomain_max_chan(uint32_t);
extern uint32_t ieee80211_regdomain_min_chan(uint32_t);

uint32_t ieee80211_regdomain_chan_in_range(uint32_t channel)
{
    uint32_t band = chm_get_band_from_chan(channel);
    uint32_t max_channel = ieee80211_regdomain_max_chan(band);

    if (channel > max_channel)
        return 0;

    return channel >= ieee80211_regdomain_min_chan(band);
}
