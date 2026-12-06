/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_station_get_config_local(void *);

int wifi_station_get_config(void *config)
{
    return wifi_station_get_config_local(config);
}
