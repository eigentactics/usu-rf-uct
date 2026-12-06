/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vap.h"

extern void ieee80211_sta_new_state(void *, uint32_t, uint32_t);

void esp_wifi_deauthenticate_internal(uint8_t reason)
{
    const struct net80211_vap *sta = net80211_sta_vap();
    if (sta->state == NET80211_S_INIT)
        return;
    uint8_t status = sta->connect_status;
    if (status == 1 || status == 2 || status == 5)
        ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, (uint32_t)reason << 8);
}
