/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern const uint8_t *ieee80211_get_regdomain(const char *);
extern int chm_get_band_from_chan(uint8_t);

int ieee80211_regdomain_get_country_info(const char *country,
                                        uint8_t *info,
                                        uint8_t *last_channel)
{
    const uint8_t *domain = ieee80211_get_regdomain(country);
    if (domain == NULL)
        return -1;

    /* Preserve the external call rather than inlining the three-byte copy. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(info, country, 3);

    for (uint8_t i = 0; i < domain[0]; ++i) {
        const uint8_t *entry = domain + 4u * i;
        uint8_t last = entry[3];
        uint8_t first = entry[2];

        if (chm_get_band_from_chan(last) != 1)
            continue;

        if (info[3] == 0)
            info[3] = first;

        info[4] = (uint8_t)(info[4] + 1 + last - first);
        *last_channel = last;

        unsigned field = (unsigned)entry[4] | ((unsigned)entry[5] << 8);
        info[5] = (uint8_t)((field >> 3) & 0x3fu);
    }

    return 0;
}
