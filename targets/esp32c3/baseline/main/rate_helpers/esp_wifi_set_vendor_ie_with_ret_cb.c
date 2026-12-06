/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_vnd_ie_cb_with_ret_process(void *);

/* Request: arg2 the callback, arg3 its context. */
int esp_wifi_set_vendor_ie_with_ret_cb(void *callback, void *context)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_VND_IE_CB_WITH_RET;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg3.ptr = context;
    req->arg2.ptr = callback;
    req->handler = wifi_set_vnd_ie_cb_with_ret_process;
    return ieee80211_ioctl(req);
}
