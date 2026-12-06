/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_restart_process(void *);

/* Unlike the other wrappers, this one does not check wifi_init_completed. */
int esp_wifi_restart(void)
{
    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_restart_process;
    req->cmd = WIFI_IOCTL_RESTART;
    return ieee80211_ioctl(req);
}
