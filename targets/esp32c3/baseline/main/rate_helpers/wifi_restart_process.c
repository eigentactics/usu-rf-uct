/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/nvs.h"
#include "net80211/config.h"
#include "net80211/funcs.h"

extern void wifi_station_stop(void);

int wifi_restart_process(void *arg)
{
    (void)arg;
    const uint8_t mode = g_wifi_nvs->opmode;
    if (mode == 1 || mode == 3) /* WIFI_MODE_STA, WIFI_MODE_APSTA */
        wifi_station_stop();
    if (mode == 2 || mode == 3) { /* WIFI_MODE_AP, WIFI_MODE_APSTA */
        void (*callback)(void) =
            (void (*)(void))net80211_funcs->wifi_softap_stop;
        if (callback)
            callback();
    }
    return 1;
}
