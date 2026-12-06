/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void ieee80211_ifdetach(void);

int wifi_hmac_deinit(void)
{
    ieee80211_ifdetach();
    return 0;
}
