/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_configure_wake_interval_process(void *);

/* Request: arg2 is the wake interval. */
int esp_wifi_connectionless_module_set_wake_interval(uint32_t interval)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_CONFIGURE_WAKE_INTERVAL;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.u32 = interval;
    req->handler = wifi_configure_wake_interval_process;
    return ieee80211_ioctl(req);
}
