/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/nvs.h"

uint8_t * wifi_sta_get_prof_password(void)
{
    return g_wifi_nvs->sta_pswd;
}
