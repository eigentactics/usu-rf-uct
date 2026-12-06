/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void pm_on_sample_beacon(void *);

int wifi_sample_beacon_process(void *arg)
{
    pm_on_sample_beacon(arg);
    return 0;
}
