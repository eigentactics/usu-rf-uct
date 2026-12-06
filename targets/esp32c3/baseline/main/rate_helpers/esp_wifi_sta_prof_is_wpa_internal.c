/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

/* WPA (v1) profile, or WPA2-Enterprise whose dot11_authmode byte is 5. */
int esp_wifi_sta_prof_is_wpa_internal(void)
{
    switch (g_ic.sta_security.authmode) {
    case NET80211_AUTH_WPA_UNSPEC:
    case NET80211_AUTH_WPA_PSK:
    case NET80211_AUTH_WPA_CCKM:
        return 1;
    default:
        return g_ic.sta_security.auth_word == (NET80211_AUTH_WPA2_ENT << 8 | 5);
    }
}
