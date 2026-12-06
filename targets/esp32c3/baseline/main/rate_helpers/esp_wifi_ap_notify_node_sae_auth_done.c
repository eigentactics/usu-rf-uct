/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_ap_sta_sae_auth_done_process(void *);

/* Request: arg2 is the station node. Returns 1 when the request succeeded. */
int esp_wifi_ap_notify_node_sae_auth_done(uint8_t *node)
{
    if (node == NULL)
        return 0;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return 0;

    req->cmd = WIFI_IOCTL_AP_STA_SAE_AUTH_DONE;
    req->handler = wifi_ap_sta_sae_auth_done_process;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.ptr = node;
    return ieee80211_ioctl(req) == ESP_OK;
}
