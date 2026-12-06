/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"

/* WIFI_IOCTL_SET_VND_IE_CB: arg2 is the callback, arg3 its context. */
int wifi_set_vnd_ie_cb_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    void *ptr;

    memcpy(&ptr, &req->arg2, sizeof ptr);
    g_ic.vnd_ie_cb = ptr;

    memcpy(&ptr, &req->arg3, sizeof ptr);
    g_ic.vnd_ie_cb_ctx = ptr;

    return 0;
}
