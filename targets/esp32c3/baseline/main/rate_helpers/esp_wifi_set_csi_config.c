/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"
#include "core/wifi_menuconfig.h"

extern int wifi_csi_set_config(void *);

#define CSI_CONFIG_SIZE 8           /* sizeof(wifi_csi_config_t) */

/*
 * The request is allocated with the 8-byte wifi_csi_config_t appended
 * (32 bytes); the copy starts at +20 (arg3), leaving the last 4 unused.
 */
int esp_wifi_set_csi_config(const void *config)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1 && g_ic.promiscuous == 0)
        return ESP_ERR_WIFI_NOT_STARTED;

    if (config == NULL)
        return ESP_ERR_INVALID_ARG;

    if (g_wifi_menuconfig.csi_enable == 0)
        return ESP_FAIL;

    struct wifi_ioctl_req *req =
        g_osi_funcs_p->_wifi_zalloc(sizeof *req + CSI_CONFIG_SIZE);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_CSI_CONFIG;
    req->handler = wifi_csi_set_config;
    req->arg.bytes[0] = req->arg.bytes[1] = req->arg.bytes[2] = 0;
    req->arg2.bytes[0] = req->arg2.bytes[1] =
        req->arg2.bytes[2] = req->arg2.bytes[3] = 0;

    /* Keep the external memcpy call rather than inlining the payload copy. */
    void *(*volatile copy_payload)(void *, const void *, size_t) = memcpy;
    copy_payload(&req->arg3, config, CSI_CONFIG_SIZE);

    return ieee80211_ioctl(req);
}
