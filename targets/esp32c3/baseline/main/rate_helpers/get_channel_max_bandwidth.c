/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int chm_get_band_from_chan(uint8_t);
extern uint8_t ieee80211_regdomain_min_chan(uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

static uint32_t bandwidth_for_channel(uint8_t channel,
                                      const uint8_t *entry,
                                      unsigned count)
{
    for (unsigned i = 0; i < count; ++i, entry += 4) {
        if (channel >= entry[0] && channel <= entry[1]) {
            uint32_t flags = (uint32_t)entry[2] |
                             ((uint32_t)entry[3] << 8);
            return flags & 7u;
        }
    }

    return 0;
}

uint32_t get_channel_max_bandwidth(uint8_t channel, const uint8_t *rd)
{
    if (rd == 0) {
        wifi_log(1u, 1u, 1u, "rd is null");
        return 0;
    }

    const uint8_t *entries = rd + 2;
    uint32_t bandwidth;

    /* A matching entry can encode zero, so test the range, not the result. */
    unsigned count = rd[0];
    for (unsigned i = 0; i < count; ++i) {
        const uint8_t *entry = entries + 4u * i;
        if (channel >= entry[0] && channel <= entry[1]) {
            bandwidth = (uint32_t)entry[2] | ((uint32_t)entry[3] << 8);
            return bandwidth & 7u;
        }
    }

    if (channel == 14u)
        return 1u;

    int band = chm_get_band_from_chan(channel);
    uint8_t min_channel = ieee80211_regdomain_min_chan((uint32_t)band);

    return bandwidth_for_channel(min_channel, entries, rd[0]);
}
