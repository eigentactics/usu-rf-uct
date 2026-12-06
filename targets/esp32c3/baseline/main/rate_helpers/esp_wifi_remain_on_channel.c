/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_roc_process(void *);

/* params: wifi_roc_req_t, interface first. Request: arg3 is params. */
int esp_wifi_remain_on_channel(uint32_t *params)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (params == NULL)
        return ESP_ERR_INVALID_ARG;

    uint32_t iface = params[0];
    if (iface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;

    /* STA needs WIFI_MODE_STA or APSTA, AP needs WIFI_MODE_AP or APSTA. */
    uint32_t mode = g_wifi_nvs->opmode;
    if ((iface == WIFI_IF_STA && (mode & 253u) != WIFI_MODE_STA) ||
        (iface == WIFI_IF_AP && iface < mode - WIFI_MODE_AP)) {
        wifi_log(1u, 2u, 1u, "%s: Interface %d not available in mode %d",
                 "esp_wifi_remain_on_channel", (int)iface, (int)mode);
        return ESP_ERR_WIFI_MODE;
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_ROC;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg3.ptr = params;
    req->handler = wifi_roc_process;
    req->arg2.u32 = 0;

    return ieee80211_ioctl(req);
}
