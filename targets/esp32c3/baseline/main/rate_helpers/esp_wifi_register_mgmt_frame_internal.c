/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_register_mgmt_frame(void *);

/* Request: arg2 and arg3 carry the caller's two arguments unchanged. */
int esp_wifi_register_mgmt_frame_internal(uint32_t arg0, uint32_t arg1)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *buffer = g_osi_funcs_p->_wifi_zalloc(sizeof *buffer);
    if (buffer == NULL)
        return ESP_ERR_NO_MEM;

    /* Volatile stores keep the retail store order. */
    volatile struct wifi_ioctl_req *req = buffer;
    req->cmd = WIFI_IOCTL_REGISTER_MGMT_FRAME;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg3.u32 = arg1;
    req->arg2.u32 = arg0;
    req->handler = wifi_register_mgmt_frame;
    return ieee80211_ioctl(buffer);
}
