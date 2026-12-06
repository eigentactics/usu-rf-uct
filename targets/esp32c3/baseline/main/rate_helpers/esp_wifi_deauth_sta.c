/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_deauth_sta_process(void *);

/* Request: arg2 is the association ID (0 deauthenticates every station). */
int esp_wifi_deauth_sta(uint16_t aid)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_DEAUTH_STA;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.u32 = aid;
    req->handler = wifi_deauth_sta_process;
    return ieee80211_ioctl(req);
}
