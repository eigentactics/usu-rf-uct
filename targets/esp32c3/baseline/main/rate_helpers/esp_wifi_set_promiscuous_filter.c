/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_promis_filter_process(void *);

/* Request: arg2 is the caller's wifi_promiscuous_filter_t. */
int esp_wifi_set_promiscuous_filter(const void *filter)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;
    if (filter == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *request = g_osi_funcs_p->_wifi_zalloc(sizeof *request);

    /* The retail wrapper ignores both allocation failure and the result. */
    if (request != NULL) {
        /* Volatile stores keep the retail store order. */
        volatile struct wifi_ioctl_req *req = request;
        req->cmd = WIFI_IOCTL_SET_PROMIS_FILTER;
        req->handler = wifi_set_promis_filter_process;
        req->arg.u16 = 0;
        req->arg.bytes[2] = 0;
        req->arg2.cptr = filter;
        (void)ieee80211_ioctl(request);
    }

    return ESP_OK;
}
