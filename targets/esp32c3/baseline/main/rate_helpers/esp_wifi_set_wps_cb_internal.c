/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_wps_cb_process(void *);

/* Request: arg2 is the WPS callback table. */
int esp_wifi_set_wps_cb_internal(void *callback)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *buffer = g_osi_funcs_p->_wifi_zalloc(sizeof *buffer);
    if (buffer == NULL)
        return ESP_ERR_NO_MEM;

    /* Volatile stores keep the retail store order. */
    volatile struct wifi_ioctl_req *req = buffer;
    req->cmd = WIFI_IOCTL_SET_WPS_CB;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.ptr = callback;
    req->handler = wifi_set_wps_cb_process;
    return ieee80211_ioctl(buffer);
}
