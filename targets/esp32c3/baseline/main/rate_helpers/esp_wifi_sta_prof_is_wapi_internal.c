/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

int esp_wifi_sta_prof_is_wapi_internal(void)
{
    switch (g_ic.sta_security.authmode) {
    case NET80211_AUTH_WAPI_PSK:
    case NET80211_AUTH_WAPI_CERT:
        return 1;
    default:
        return 0;
    }
}
