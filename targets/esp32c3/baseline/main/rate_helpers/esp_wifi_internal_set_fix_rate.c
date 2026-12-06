/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_fix_rate_process(void *);

/* Request: arg.bytes[0] interface, [1] enable, arg2 the wifi_phy_rate_t. */
int esp_wifi_internal_set_fix_rate(uint32_t interface, uint8_t enable,
                                  uint32_t rate)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;
    if (g_ic.init_state <= 1u)
        return ESP_ERR_WIFI_NOT_STARTED;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_FIX_RATE;
    req->arg.bytes[0] = (uint8_t)interface;
    req->arg.bytes[1] = enable;
    req->arg.bytes[2] = 0;
    req->arg2.u32 = rate;
    req->handler = wifi_set_fix_rate_process;
    return ieee80211_ioctl(req);
}
