/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Country (regulatory domain) types shared by ieee80211_regdomain.o and the
 * esp_wifi_*_country* wrappers in ieee80211_api.o.
 *
 * struct wifi_country is wifi_country_t from ESP-IDF v6.1.1
 * components/esp_wifi/include/esp_wifi_types_generic.h for a target without
 * CONFIG_SOC_WIFI_SUPPORT_5G (no wifi_5g_channel_mask): the retail
 * ieee80211_regdomain_update compares and copies exactly 12 bytes, and
 * g_wifi_nvs->country is the same 12-byte record.
 */
#ifndef NET80211_REGDOMAIN_H
#define NET80211_REGDOMAIN_H

#include <stddef.h>
#include <stdint.h>

/* wifi_country_policy_t */
#define WIFI_COUNTRY_POLICY_AUTO    0
#define WIFI_COUNTRY_POLICY_MANUAL  1

struct wifi_country {
    char cc[3];                     /* +0: country code string */
    uint8_t schan;                  /* +3: first allowed 2.4 GHz channel */
    uint8_t nchan;                  /* +4: number of allowed channels */
    int8_t max_tx_power;            /* +5 */
    uint8_t reserved_6[2];
    uint32_t policy;                /* +8: WIFI_COUNTRY_POLICY_* */
};

_Static_assert(offsetof(struct wifi_country, schan) == 3, "schan");
_Static_assert(offsetof(struct wifi_country, nchan) == 4, "nchan");
_Static_assert(offsetof(struct wifi_country, max_tx_power) == 5, "max_tx_power");
_Static_assert(offsetof(struct wifi_country, policy) == 8, "policy");
_Static_assert(sizeof(struct wifi_country) == 12, "wifi_country_t size");

/*
 * The country in force: the joined AP's country while the STA runs under
 * WIFI_COUNTRY_POLICY_AUTO, otherwise g_wifi_nvs->country.
 */
struct wifi_country *ieee80211_regdomain_get_country(void);

#endif /* NET80211_REGDOMAIN_H */
