/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_sta_restore_default_mac(void);

int wifi_sta_restore_default_mac_wrapper(void)
{
    return wifi_sta_restore_default_mac();
}
