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
extern int wifi_get_protocol_process(void *);

/*
 * Request: arg.bytes[0] interface; the handler fills the 2.4 GHz protocol
 * through arg2 or the 5 GHz one through arg3, whichever band mode is set.
 */
int esp_wifi_get_protocol(uint32_t interface, uint8_t *protocol)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;
    if (protocol == NULL)
        return ESP_ERR_INVALID_ARG;

    if (g_wifi_nvs->band_mode == WIFI_BAND_MODE_AUTO) {
        wifi_log(1, 3, 1, "can not get wifi protocol under WiFi band mode WIFI_BAND_MODE_AUTO, please use esp_wifi_get_protocols instead");
        return ESP_ERR_NOT_SUPPORTED;
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_GET_PROTOCOL;
    req->handler = wifi_get_protocol_process;

    struct wifi_nvs *nvs = g_wifi_nvs;
    req->arg.bytes[0] = (uint8_t)interface;
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;

    uint32_t mode = nvs->band_mode;
    uint8_t *protocol_2g = mode == WIFI_BAND_MODE_2G_ONLY ? protocol : NULL;
    uint8_t *protocol_5g = mode == WIFI_BAND_MODE_5G_ONLY ? protocol : NULL;
    req->arg2.ptr = protocol_2g;
    req->arg3.ptr = protocol_5g;

    return ieee80211_ioctl(req);
}
