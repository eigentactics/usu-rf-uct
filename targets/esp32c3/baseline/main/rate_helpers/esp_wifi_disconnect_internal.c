/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_disconnect_process(void *);

int esp_wifi_disconnect_internal(void)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_disconnect_process;
    req->cmd = WIFI_IOCTL_DISCONNECT;
    return ieee80211_ioctl(req);
}
