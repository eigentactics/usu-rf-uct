/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

extern void pm_on_coex_start(void *);

int wifi_on_coex_start_process(void *arg)
{
    if ((g_wifi_nvs->opmode & 0xfdu) != 1u) /* not STA or APSTA */
        return ESP_ERR_WIFI_MODE;
    pm_on_coex_start(arg);
    return 0;
}
