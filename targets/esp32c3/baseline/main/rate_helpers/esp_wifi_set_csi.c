/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"
#include "core/wifi_menuconfig.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int wifi_set_csi(void *);

int esp_wifi_set_csi(uint8_t enable)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1 && g_ic.promiscuous == 0)
        return ESP_ERR_WIFI_NOT_STARTED;

    if (g_wifi_menuconfig.csi_enable == 0) {
        wifi_log(1, 2, 1, "CSI not enabled in menuconfig!");
        return ESP_FAIL;
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_set_csi;
    req->cmd = WIFI_IOCTL_SET_CSI;
    req->arg.u8 = enable;
    return ieee80211_ioctl(req);
}
