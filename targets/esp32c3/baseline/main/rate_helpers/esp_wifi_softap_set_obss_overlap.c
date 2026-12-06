/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_softap_set_obss_overlap_process(void *);

int esp_wifi_softap_set_obss_overlap(uint8_t overlap)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_softap_set_obss_overlap_process;
    req->cmd = WIFI_IOCTL_SOFTAP_SET_OBSS_OVERLAP;
    req->arg.u8 = overlap;
    return ieee80211_ioctl(req);
}
