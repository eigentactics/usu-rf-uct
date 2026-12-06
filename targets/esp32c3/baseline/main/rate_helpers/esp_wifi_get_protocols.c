/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern int wifi_get_protocols_process(void *);

/* wifi_protocols_t, esp_wifi_types_generic.h */
struct wifi_protocols {
    uint16_t ghz_2g;
    uint16_t ghz_5g;
};

/*
 * Request: arg.bytes[0] interface; the handler fills ghz_2g through arg2
 * and ghz_5g through arg3, each only when its band is enabled.
 */
int esp_wifi_get_protocols(uint32_t interface, void *protocols)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;
    if (protocols == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_GET_PROTOCOLS;
    req->handler = wifi_get_protocols_process;

    const struct wifi_nvs *nvs = g_wifi_nvs;
    req->arg.bytes[0] = (uint8_t)interface;
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;

    uint32_t bands;
    memcpy(&bands, &nvs->band_mode, sizeof bands);
    struct wifi_protocols *out = protocols;
    uint16_t *ghz_2g = (bands & WIFI_BAND_MODE_2G_ONLY) ? &out->ghz_2g : NULL;
    uint16_t *ghz_5g = (bands & WIFI_BAND_MODE_5G_ONLY) ? &out->ghz_5g : NULL;
    req->arg2.ptr = ghz_2g;
    req->arg3.ptr = ghz_5g;

    return ieee80211_ioctl(req);
}
