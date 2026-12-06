/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_configure_wake_window_process(void *);

/* Request: arg.bytes[0] selector, arg3 the caller's argument. */
int esp_wifi_internal_configure_wake_window(uint8_t selector, void *argument)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (argument == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_CONFIGURE_WAKE_WINDOW;
    req->arg.bytes[0] = selector;
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;
    req->arg3.ptr = argument;
    req->handler = wifi_configure_wake_window_process;
    req->arg2.u32 = 0;

    return ieee80211_ioctl(req);
}
