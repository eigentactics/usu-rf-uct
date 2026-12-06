/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void ic_deinit(void);
extern void ieee80211_ifdetach(void);

void chip_post_deinit(void)
{
    ic_deinit();
    ieee80211_ifdetach();
}
