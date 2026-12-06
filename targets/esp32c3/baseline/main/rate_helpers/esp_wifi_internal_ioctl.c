/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_internal_ioctl_process(void *);

/* Request: arg2 is the internal command, arg3 its argument. */
int esp_wifi_internal_ioctl(uint32_t command, void *argument)
{
    if (argument == NULL)
        return ESP_ERR_INVALID_ARG;

    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_INTERNAL_IOCTL;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg3.ptr = argument;
    req->arg2.u32 = command;
    req->handler = wifi_internal_ioctl_process;

    return ieee80211_ioctl(req);
}
