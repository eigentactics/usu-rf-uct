/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

/*
 * Returns the pmf_enabled byte of the first associated station that
 * negotiated PMF, when the SoftAP is configured for PMF or WPA3
 * compatibility mode. The original reads every field through volatile
 * accesses.
 */
int wifi_ap_pmf_enabled(void)
{
    struct net80211_vap *const ap = *(struct net80211_vap *const volatile *)&g_ic.ap_vif;
    if (ap == 0)
        return 0;

    const volatile struct wifi_nvs *nvs = g_wifi_nvs;
    if (nvs->ap_pmf_e == 0 && nvs->ap_wpa3_com == 0)
        return 0;

    const unsigned int count = nvs->ap_max_conn;

    for (unsigned int i = 1; i <= count; ++i) {
        const struct net80211_node *entry =
            *(struct net80211_node *const volatile *)net80211_ap_node_slot(ap, i);

        if (entry != 0) {
            const uint8_t value = *(const volatile uint8_t *)&entry->pmf_enabled;
            if (value != 0)
                return value;
        }
    }

    return 0;
}
