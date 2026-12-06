/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

int esp_wifi_sta_is_ap_notify_completed_rsne_internal(void)
{
    return g_ic.sta_security.ap_notify_completed_rsne != 0;
}
