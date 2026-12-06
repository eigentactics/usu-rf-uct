/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/regdomain.h"
#include "net80211/vap.h"

static uint32_t load_le32(const void *src)
{
    const uint8_t *p = src;

    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

/*
 * Under WIFI_COUNTRY_POLICY_AUTO, a running STA uses the country its AP
 * advertised (the node's record, once it has a start channel);
 * otherwise the configured g_wifi_nvs->country.
 */
struct wifi_country *ieee80211_regdomain_get_country(void)
{
    struct wifi_nvs *nvs = g_wifi_nvs;
    struct wifi_country *country = &nvs->country;

    if (load_le32(&nvs->country.policy) != WIFI_COUNTRY_POLICY_AUTO)
        return country;

    const struct net80211_vap *sta =
        (const struct net80211_vap *)load_le32(&g_ic.sta_vif);
    if (sta == NULL)
        return country;

    if (load_le32(&sta->state) != NET80211_S_RUN)
        return country;

    struct net80211_node *bss = (struct net80211_node *)load_le32(&sta->bss);
    if (bss == NULL)
        return country;

    /* The joined AP's advertised country. */
    if (bss->country.schan != 0)
        return &bss->country;

    return country;
}
