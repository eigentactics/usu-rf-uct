/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

extern int esp_wifi_unregister_wpa2_cb_internal(void);

int esp_wifi_register_wpa2_cb_internal(void *callbacks)
{
    (void)esp_wifi_unregister_wpa2_cb_internal();
    g_ic.wpa2_cb = callbacks;
    return 0;
}
