/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/vap.h"

int esp_wifi_sta_is_running_internal(void)
{
    const uint8_t *sta = g_ic.sta_vif;
    uint32_t state;
    if (sta == NULL)
        return 0;
    memcpy(&state, sta + offsetof(struct net80211_vap, state), sizeof state);
    return state == NET80211_S_RUN;
}
