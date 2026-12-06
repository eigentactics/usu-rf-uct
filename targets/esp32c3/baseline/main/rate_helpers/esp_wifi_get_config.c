/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/funcs.h"

extern int wifi_init_completed(void);
extern int wifi_station_get_config_local(void *);

int esp_wifi_get_config(uint32_t interface, void *config)
{
    typedef int (*get_config_fn)(void *);

    if (!wifi_init_completed())
        return 0x3001;
    if (interface > 2u)
        return 0x3004;
    if (config == 0)
        return 0x102;
    if (interface == 0u)
        return wifi_station_get_config_local(config);

    get_config_fn get_config =
        (get_config_fn)net80211_funcs->wifi_softap_get_config;
    if (get_config == 0)
        return 0x102;

    return get_config(config);
}
