/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_get_ap_record_process(void *);

/* Request: the handler fills the wifi_ap_record_t at arg3. */
int esp_wifi_scan_get_ap_record(void *record)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    if (record == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_GET_AP_RECORD;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg3.ptr = record;
    req->handler = wifi_get_ap_record_process;
    req->arg2.u32 = 0;

    return ieee80211_ioctl(req);
}
