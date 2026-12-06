/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_sta_get_bss_channel_process(void *);

/*
 * Request: arg2 points at the one-byte channel result, arg3 is the caller's
 * argument. Returns 0 without a station VIF.
 */
uint8_t esp_wifi_sta_get_bss_channel_internal(uint8_t *argument)
{
    uint8_t result = 0;

    if (g_ic.sta_vif == NULL || argument == NULL)
        return 0;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return result;

    req->cmd = WIFI_IOCTL_STA_GET_BSS_CHANNEL;
    req->handler = wifi_sta_get_bss_channel_process;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.ptr = &result;
    req->arg3.ptr = argument;
    (void)ieee80211_ioctl(req);
    return result;
}
