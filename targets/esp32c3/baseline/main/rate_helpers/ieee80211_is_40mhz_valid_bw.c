/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *ieee80211_regdomain_get_country(void);
extern const uint8_t *ieee80211_get_regdomain(const char *);
extern uint32_t get_channel_max_bandwidth(uint8_t, const uint8_t *);

int ieee80211_is_40mhz_valid_bw(uint8_t channel)
{
    const char *country = (const char *)ieee80211_regdomain_get_country();
    const uint8_t *regdomain = ieee80211_get_regdomain(country);

    if (regdomain == 0)
        return 1;

    return get_channel_max_bandwidth(channel, regdomain) >= 2u;
}
