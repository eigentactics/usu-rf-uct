/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vap.h"

int esp_wifi_enable_sta_privacy_internal(void)
{
    struct net80211_vap *sta = *(struct net80211_vap *volatile *)&g_ic.sta_vif;
    if (sta != NULL) {
        volatile uint32_t *flags = &sta->flags;
        *flags = *flags | NET80211_VAP_F_PRIVACY;
    }
    return 1;
}
