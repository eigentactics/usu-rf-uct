/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int ieee80211_regdomain_check_channel(uint8_t);
extern uint32_t chm_get_snd_chan_mode(uint8_t);

int wifi_check_chan_param(uint8_t channel, uint32_t secondary)
{
    int allowed = ieee80211_regdomain_check_channel(channel);
    if (allowed == 0 || secondary > 2u)
        return 0;

    uint32_t mode = chm_get_snd_chan_mode(channel);
    if (secondary == 0u)
        return allowed;

    return (int)((mode >> (secondary - 1u)) & 1u);
}
