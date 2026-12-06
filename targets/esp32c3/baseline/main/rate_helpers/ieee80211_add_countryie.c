/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/regdomain.h"

/* Country element (IEEE 802.11 element ID 7). */
#define IEEE80211_ELEMID_COUNTRY 7

/*
 * Append a Country element for the country in force: the three-character
 * code and one first-channel / channel-count / max-power triplet. Nothing
 * is added for the "01" world-safe placeholder.
 */
uint8_t *ieee80211_add_countryie(uint8_t *out)
{
    struct wifi_country *country = ieee80211_regdomain_get_country();

    /* Keep the external memcmp call rather than inlining the comparison. */
    int (*volatile compare)(const void *, const void *, size_t) = memcmp;

    if (compare(country, "01", 2) == 0)
        return out;

    out[0] = IEEE80211_ELEMID_COUNTRY;
    out[2] = (uint8_t)country->cc[0];
    out[3] = (uint8_t)country->cc[1];
    out[4] = (uint8_t)country->cc[2];
    out[1] = 6;
    out[5] = country->schan;
    out[6] = country->nchan;
    out[7] = (uint8_t)country->max_tx_power;

    return out + 8;
}
