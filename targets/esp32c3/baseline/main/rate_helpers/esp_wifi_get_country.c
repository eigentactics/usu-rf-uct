/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"
#include "net80211/regdomain.h"

extern int wifi_get_country(void *);

/* Request: the handler fills the wifi_country_t at arg2. */
int esp_wifi_get_country(struct wifi_country *country)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    if (country == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_GET_COUNTRY;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.ptr = country;
    req->handler = wifi_get_country;
    req->arg3.u32 = 0;

    return ieee80211_ioctl(req);
}
