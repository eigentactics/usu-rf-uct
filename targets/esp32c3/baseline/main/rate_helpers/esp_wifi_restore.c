/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int esp_wifi_stop(void);
extern int wifi_restore_process(void *);

int esp_wifi_restore(void)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    (void)esp_wifi_stop();

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_restore_process;
    req->cmd = WIFI_IOCTL_RESTORE;
    return ieee80211_ioctl(req);
}
