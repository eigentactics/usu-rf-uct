/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_offchan_cancel_process(void *);

/* Request: arg.bytes[0] is the off-channel operation ID. */
int esp_wifi_internal_offchan_cancel(uint8_t id)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_OFFCHAN_CANCEL;
    req->arg.bytes[0] = id;
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;
    req->handler = wifi_offchan_cancel_process;
    req->arg2.u32 = 0;
    req->arg3.u32 = 0;
    return ieee80211_ioctl(req);
}
