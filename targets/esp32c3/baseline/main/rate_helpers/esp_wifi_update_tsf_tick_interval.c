/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_update_tsf_tick_interval_process(void *);

int esp_wifi_update_tsf_tick_interval(void)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_update_tsf_tick_interval_process;
    req->cmd = WIFI_IOCTL_UPDATE_TSF_TICK_INTERVAL;
    return ieee80211_ioctl(req);
}
