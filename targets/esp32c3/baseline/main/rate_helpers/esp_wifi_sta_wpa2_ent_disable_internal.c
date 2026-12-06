/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_wpa2_ent_disable_process(void *);

/* Request: arg2 is the caller's argument. */
int esp_wifi_sta_wpa2_ent_disable_internal(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_WPA2_ENT_DISABLE;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.ptr = arg;
    req->handler = wifi_wpa2_ent_disable_process;
    req->arg3.u32 = 0;

    return ieee80211_ioctl(req);
}
