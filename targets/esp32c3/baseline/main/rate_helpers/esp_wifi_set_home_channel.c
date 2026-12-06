/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_home_channel_process(void *);

/* Request: arg.bytes[0] primary channel, [1] wifi_second_chan_t. */
int esp_wifi_set_home_channel(uint8_t primary, uint32_t secondary)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1 && g_ic.promiscuous == 0)
        return ESP_ERR_WIFI_NOT_STARTED;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_set_home_channel_process;
    req->cmd = WIFI_IOCTL_SET_HOME_CHANNEL;
    req->arg.bytes[0] = primary;
    req->arg.bytes[1] = (uint8_t)secondary;

    return ieee80211_ioctl(req);
}
