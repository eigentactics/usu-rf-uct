/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t chm_check_channel_is_valid(uint32_t);
extern uint32_t chm_get_band_from_chan(uint32_t);
extern uint32_t ieee80211_regdomain_ap_max_chan(uint32_t);
extern uint32_t ieee80211_regdomain_ap_min_chan(uint32_t);

uint32_t ieee80211_regdomain_check_ap_channel(uint32_t channel)
{
    uint32_t valid = chm_check_channel_is_valid(channel);
    if (valid == 0)
        return 0;

    uint32_t band = chm_get_band_from_chan(channel);
    if (channel > ieee80211_regdomain_ap_max_chan(band))
        return 0;

    if (channel < ieee80211_regdomain_ap_min_chan(band))
        return 0;

    return valid;
}
