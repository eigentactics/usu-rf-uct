/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int wifi_set_band_mode_process(void *);

int esp_wifi_set_band_mode(uint32_t mode)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    if (mode < WIFI_BAND_MODE_2G_ONLY || mode > WIFI_BAND_MODE_AUTO) {
        wifi_log(1, 1, 1, "Can not support band mode %d", (unsigned int)mode);
        return ESP_ERR_INVALID_ARG;
    }

    /* 5G_ONLY and AUTO both include the 5 GHz bit. */
    if (mode & WIFI_BAND_MODE_5G_ONLY) {
        wifi_log(1, 1, 1, "This chip only support 2.4G band mode");
        return ESP_ERR_INVALID_ARG;
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_set_band_mode_process;
    req->cmd = WIFI_IOCTL_SET_BAND_MODE;
    req->arg.u8 = (uint8_t)mode;
    return ieee80211_ioctl(req);
}
