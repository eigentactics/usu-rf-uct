/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

/* WPA2 and WPA3 profiles. WAPI, WPA (v1) and open are not RSN. */
int esp_wifi_sta_prof_is_rsn_internal(void)
{
    switch (g_ic.sta_security.authmode) {
    case NET80211_AUTH_WPA2_ENT:
    case NET80211_AUTH_WPA2_PSK:
    case NET80211_AUTH_WPA2_CCKM:
    case NET80211_AUTH_WPA2_PSK_SHA256:
    case NET80211_AUTH_WPA3_PSK:
    case NET80211_AUTH_WPA2_ENT_SHA256:
    case NET80211_AUTH_WPA2_ENT_SHA384_SUITE_B:
    case NET80211_AUTH_WPA2_FT_PSK:
    case NET80211_AUTH_WPA3_OWE:
    case NET80211_AUTH_WPA3_PSK_EXT_KEY:
    case NET80211_AUTH_WPA3_DPP:
    case NET80211_AUTH_WPA3_FT_SAE:
        return 1;
    default:
        return 0;
    }
}
