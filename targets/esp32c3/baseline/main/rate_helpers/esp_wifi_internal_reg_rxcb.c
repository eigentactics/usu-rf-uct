/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_rxcb_process(void *);

/* Request: arg.bytes[0] interface, arg2 the receive callback. */
int esp_wifi_internal_reg_rxcb(uint32_t interface_id, void *callback)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface_id >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_RXCB;
    req->arg.bytes[0] = (uint8_t)interface_id;
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;
    req->arg2.ptr = callback;
    req->handler = wifi_set_rxcb_process;
    return ieee80211_ioctl(req);
}
