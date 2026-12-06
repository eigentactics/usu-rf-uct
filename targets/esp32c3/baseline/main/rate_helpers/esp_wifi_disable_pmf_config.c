/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_disable_pmf_config_process(void *);

int esp_wifi_disable_pmf_config(uint32_t interface_id)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface_id >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_disable_pmf_config_process;
    req->cmd = WIFI_IOCTL_DISABLE_PMF_CONFIG;
    req->arg.u8 = (uint8_t)interface_id;
    return ieee80211_ioctl(req);
}
