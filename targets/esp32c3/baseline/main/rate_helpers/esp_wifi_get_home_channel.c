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

extern int wifi_get_home_channel_process(void *);

/* Request: as esp_wifi_get_channel, outputs at arg2 and arg3. */
int esp_wifi_get_home_channel(uint8_t *primary, uint32_t *secondary)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    if (primary == NULL || secondary == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_GET_HOME_CHANNEL;
    memset(&req->arg, 0, 3);
    req->arg3.ptr = secondary;
    req->arg2.ptr = primary;
    req->handler = wifi_get_home_channel_process;
    return ieee80211_ioctl(req);
}
