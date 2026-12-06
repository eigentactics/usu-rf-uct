/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int wifi_set_bw_process(void *);

/* wifi_bandwidths_t, esp_wifi_types_generic.h (wifi_bandwidth_t is an enum) */
struct wifi_bandwidths {
    uint32_t ghz_2g;
    uint32_t ghz_5g;
};

/* Request: as esp_wifi_set_bandwidth (interface, 2.4 GHz, 5 GHz). */
int esp_wifi_set_bandwidths(uint32_t interface, const void *bandwidths)
{
    const struct wifi_bandwidths *bw = bandwidths;

    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;
    if (bw == NULL)
        return ESP_ERR_INVALID_ARG;

    if (bw->ghz_5g != 0) {
        wifi_log(1, 3, 1, "5G is not supported, can not set wifi bandwidth of 5G band");
        return ESP_ERR_NOT_SUPPORTED;
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_BW;
    req->handler = wifi_set_bw_process;
    req->arg.bytes[0] = (uint8_t)interface;
    uint32_t band_mask = g_wifi_nvs->band_mode;
    req->arg.bytes[1] = (band_mask & WIFI_BAND_MODE_2G_ONLY) ? (uint8_t)bw->ghz_2g : 0;
    req->arg.bytes[2] = (band_mask & WIFI_BAND_MODE_5G_ONLY) ? (uint8_t)bw->ghz_5g : 0;

    return ieee80211_ioctl(req);
}
