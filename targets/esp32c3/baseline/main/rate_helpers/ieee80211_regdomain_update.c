/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/regdomain.h"
#include "net80211/vap.h"

extern int chm_get_current_band(void);
extern int ieee80211_update_phy_country(void);

typedef uint32_t regdomain_word __attribute__((__may_alias__));

static uint32_t regdomain_load_word(const void *address)
{
    return *(const volatile regdomain_word *)address;
}

/* The STA VAP is associating or running (net80211_vap.state). */
static int regdomain_phy_mode(const uint8_t *config)
{
    uint32_t mode = regdomain_load_word(config + offsetof(struct net80211_vap, state));
    return mode == NET80211_S_ASSOC || mode == NET80211_S_RUN;
}

/*
 * Parse a Country IE (ie[0] = 7, ie[1] = length, then the code and
 * first-channel/channel-count/max-power triplets) into dst as a
 * wifi_country_t. Returns 1 when dst now holds a usable country. A change
 * marks the SoftAP beacon for rebuilding.
 */
int ieee80211_regdomain_update(uint8_t *dst, const uint8_t *ie)
{
    struct wifi_nvs *nvs = *(struct wifi_nvs *volatile *)&g_wifi_nvs;
    const uint8_t *config =
        (const uint8_t *)(uintptr_t)regdomain_load_word(&g_ic.sta_vif);
    int band = chm_get_current_band();

    if (dst == NULL || ie == NULL)
        return 0;

    uint8_t count = (uint8_t)(((int)ie[1] - 3) / 3);
    if (band == 1 && count > 1)
        return 0;

    struct wifi_country country = {0};
    country.cc[0] = (char)ie[2];
    country.cc[1] = (char)ie[3];
    country.cc[2] = (char)ie[4];

    if (band == 1 && count != 0) {
        const uint8_t *triplet = ie + 5;
        unsigned first = triplet[0];

        if (first <= 14) {
            unsigned channels = triplet[1];

            if (first + channels <= 15) {
                country.schan = (uint8_t)first;
                country.nchan = (uint8_t)channels;
                memcpy(&country.max_tx_power, &triplet[2], 1);
            }
        }
    }

    if (country.schan == 0)
        return 0;

    /* Keep the external calls even when libc builtins are enabled. */
    int (*volatile compare)(const void *, const void *, size_t) = memcmp;
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    if (regdomain_load_word(&nvs->country.policy) == WIFI_COUNTRY_POLICY_AUTO &&
        regdomain_phy_mode(config) &&
        compare(&nvs->country, &country, sizeof country) != 0) {
        (void)ieee80211_update_phy_country();
        g_ic.beacon_update_pending = 1;   /* the beacon's country IE changes */
    }

    if (compare(dst, &country, sizeof country) == 0)
        return 1;

    (void)copy(dst, &country, sizeof country);
    uint32_t policy = regdomain_load_word(&nvs->country.policy);
    g_ic.beacon_update_pending = 1;   /* the beacon's country IE changes */

    if (policy != WIFI_COUNTRY_POLICY_MANUAL && regdomain_phy_mode(config))
        (void)ieee80211_update_phy_country();

    return 1;
}
