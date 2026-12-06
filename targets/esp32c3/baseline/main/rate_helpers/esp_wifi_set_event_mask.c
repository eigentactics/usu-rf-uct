/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_event_mask(void *);

/* Request: arg2 is the WIFI_EVENT_MASK_* bitmap. */
int esp_wifi_set_event_mask(uint32_t mask)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_EVENT_MASK;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.u32 = mask;
    req->handler = wifi_set_event_mask;
    return ieee80211_ioctl(req);
}
