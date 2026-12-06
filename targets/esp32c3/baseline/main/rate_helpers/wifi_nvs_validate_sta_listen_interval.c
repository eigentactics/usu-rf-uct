/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/nvs.h"

/* A zero STA listen interval becomes the ESP-IDF default of 3 beacons. */
int wifi_nvs_validate_sta_listen_interval(void)
{
    volatile uint16_t *listen_interval = &g_wifi_nvs->sta_lis_intval;

    if (*listen_interval == 0)
        *listen_interval = 3;

    return 0;
}
