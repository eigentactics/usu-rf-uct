/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int ic_beacon_monitor_configure(void *);

int esp_wifi_beacon_monitor_configure(void *config)
{
    return ic_beacon_monitor_configure(config);
}
