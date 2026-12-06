/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern int wifi_get_bw_process(void *);

/* wifi_bandwidths_t, esp_wifi_types_generic.h (wifi_bandwidth_t is an enum) */
struct wifi_bandwidths {
    uint32_t ghz_2g;
    uint32_t ghz_5g;
};

/* Request: as esp_wifi_get_bandwidth, one output per enabled band. */
int esp_wifi_get_bandwidths(uint32_t interface, void *out)
{
    struct wifi_bandwidths *bw = out;

    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;
    if (bw == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_GET_BW;
    req->handler = wifi_get_bw_process;
    req->arg.bytes[0] = (uint8_t)interface;
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;

    uint32_t bands = g_wifi_nvs->band_mode;
    req->arg2.ptr = (bands & WIFI_BAND_MODE_2G_ONLY) ? &bw->ghz_2g : NULL;
    req->arg3.ptr = (bands & WIFI_BAND_MODE_5G_ONLY) ? &bw->ghz_5g : NULL;

    return ieee80211_ioctl(req);
}
