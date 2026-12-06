/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_get_sta_list_process(void *);

/* sta_list: wifi_sta_list_t *, which the handler reads from arg3. */
int esp_wifi_ap_get_sta_list(void *sta_list)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (sta_list == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_GET_STA_LIST;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg3.ptr = sta_list;
    req->handler = wifi_get_sta_list_process;
    req->arg2.u32 = 0;

    return ieee80211_ioctl(req);
}
