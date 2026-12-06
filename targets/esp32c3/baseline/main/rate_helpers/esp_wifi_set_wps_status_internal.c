/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_wps_status_process(void *);

int esp_wifi_set_wps_status_internal(uint32_t status)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_set_wps_status_process;
    req->cmd = WIFI_IOCTL_SET_WPS_STATUS;
    req->arg.u8 = (uint8_t)status;
    return ieee80211_ioctl(req);
}
