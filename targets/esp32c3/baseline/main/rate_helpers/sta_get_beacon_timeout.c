/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

uint16_t sta_get_beacon_timeout(void)
{
    const struct net80211_vap *sta = net80211_sta_vap();

    if (sta != NULL && sta->bss != NULL && sta->state == NET80211_S_RUN)
        return sta->inactive_time;

    return g_wifi_nvs->sta_ina_time;
}
