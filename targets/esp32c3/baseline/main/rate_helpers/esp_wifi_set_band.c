/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_band_process(void *);

int esp_wifi_set_band(uint32_t band)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    if (band != WIFI_BAND_2G && band != WIFI_BAND_5G)
        return ESP_ERR_INVALID_ARG;

    /* The band must be one the current band mode allows (the memcpy
       keeps the retail branch layout). */
    uint32_t mode;
    memcpy(&mode, &g_wifi_nvs->band_mode, sizeof mode);
    if ((mode == WIFI_BAND_MODE_2G_ONLY && band == WIFI_BAND_5G) ||
        (mode == WIFI_BAND_MODE_5G_ONLY && band == WIFI_BAND_2G))
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_set_band_process;
    req->cmd = WIFI_IOCTL_SET_BAND;
    req->arg.u8 = (uint8_t)band;
    return ieee80211_ioctl(req);
}
