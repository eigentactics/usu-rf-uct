/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

/* Internal authmode of the current STA profile (enum net80211_authmode). */
uint8_t esp_wifi_sta_get_prof_authmode_internal(void)
{
    return g_ic.sta_security.authmode;
}
