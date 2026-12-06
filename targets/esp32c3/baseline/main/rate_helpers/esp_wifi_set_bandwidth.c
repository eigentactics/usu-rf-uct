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

/*
 * Request: arg.bytes[0] interface, [1] 2.4 GHz bandwidth, [2] 5 GHz
 * bandwidth; the band that is not selected stays 0.
 */
int esp_wifi_set_bandwidth(uint32_t interface, uint32_t bandwidth)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;

    if (g_wifi_nvs->band_mode == WIFI_BAND_MODE_AUTO) {
        wifi_log(1, 3, 1, "can not set wifi Bandwidth under WiFi band mode WIFI_BAND_MODE_AUTO, please use esp_wifi_set_bandwidths instead");
        return ESP_ERR_NOT_SUPPORTED;
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_BW;
    req->handler = wifi_set_bw_process;
    req->arg.bytes[0] = (uint8_t)interface;

    /* The band mode is read again after the allocator call. */
    uint32_t band_mode = g_wifi_nvs->band_mode;
    req->arg.bytes[1] = band_mode == WIFI_BAND_MODE_2G_ONLY ? (uint8_t)bandwidth : 0;
    req->arg.bytes[2] = band_mode == WIFI_BAND_MODE_5G_ONLY ? (uint8_t)bandwidth : 0;

    return ieee80211_ioctl(req);
}
