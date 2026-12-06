/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

extern int wifi_init_completed(void);

int esp_wifi_internal_set_sta_ip(void)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (g_ic.init_state <= 1)
        return 0x3002;

    g_ic.sta_ip_set = 1;
    return 0;
}
