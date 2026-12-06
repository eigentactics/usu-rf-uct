/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void *s_wifi_task_hdl;

int ieee80211_ioctl_deinit(void)
{
    s_wifi_task_hdl = 0;
    return 0;
}
