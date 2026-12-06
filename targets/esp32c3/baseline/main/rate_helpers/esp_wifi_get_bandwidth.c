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
extern int wifi_get_bw_process(void *);

/*
 * Request: arg.bytes[0] interface; the handler fills the 2.4 GHz bandwidth
 * through arg2 or the 5 GHz one through arg3, whichever band mode is set.
 */
int esp_wifi_get_bandwidth(uint32_t interface, uint32_t *bandwidth)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;
    if (bandwidth == NULL)
        return ESP_ERR_INVALID_ARG;

    if (g_wifi_nvs->band_mode == WIFI_BAND_MODE_AUTO) {
        wifi_log(1, 3, 1, "can not get wifi bandwidth under WiFi band mode WIFI_BAND_MODE_AUTO, please use esp_wifi_get_bandwidths instead");
        return ESP_ERR_NOT_SUPPORTED;
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_GET_BW;
    req->handler = wifi_get_bw_process;

    const struct wifi_nvs *nvs = g_wifi_nvs;
    req->arg.bytes[0] = (uint8_t)interface;
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;
    uint32_t mode = nvs->band_mode;

    uint32_t *bw_2g = mode == WIFI_BAND_MODE_2G_ONLY ? bandwidth : NULL;
    req->arg2.ptr = bw_2g;

    uint32_t *bw_5g = mode == WIFI_BAND_MODE_5G_ONLY ? bandwidth : NULL;
    req->arg3.ptr = bw_5g;

    return ieee80211_ioctl(req);
}
