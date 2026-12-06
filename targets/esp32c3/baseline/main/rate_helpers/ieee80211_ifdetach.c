/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void ieee80211_freedom_deinit(void);
extern void ieee80211_ftm_detach(void);
extern void ieee80211_scan_deattach(void);
extern int ieee80211_phy_deinit(void);

int ieee80211_ifdetach(void)
{
    ieee80211_freedom_deinit();
    ieee80211_ftm_detach();
    ieee80211_scan_deattach();
    (void)ieee80211_phy_deinit();
    return 0;
}
