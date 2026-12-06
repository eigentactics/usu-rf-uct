/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_update_listen_interval_process(void *);

/* Request: arg2 is the listen interval. */
int esp_wifi_update_listen_interval(uint32_t interval)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_UPDATE_LISTEN_INTERVAL;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.u32 = interval;
    req->handler = wifi_update_listen_interval_process;
    return ieee80211_ioctl(req);
}
