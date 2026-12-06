/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_rssi_threshold(void *);

/* Request: arg2 is the RSSI threshold in dBm. */
int esp_wifi_set_rssi_threshold(int32_t threshold)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *buf = g_osi_funcs_p->_wifi_zalloc(sizeof *buf);
    if (buf == NULL)
        return ESP_ERR_NO_MEM;

    /* Volatile stores keep the retail store order. */
    volatile struct wifi_ioctl_req *req = buf;
    req->cmd = WIFI_IOCTL_SET_RSSI_THRESHOLD;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.i32 = threshold;
    req->handler = wifi_set_rssi_threshold;
    return ieee80211_ioctl(buf);
}
