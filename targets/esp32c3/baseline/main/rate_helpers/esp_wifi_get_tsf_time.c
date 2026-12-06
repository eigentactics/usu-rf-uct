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

extern int wifi_get_tsf_time_process(void *);

/*
 * Request: arg.bytes[0] interface, arg3 the int64_t result. From an ISR the
 * handler runs directly on a zeroed stack request instead.
 */
int64_t esp_wifi_get_tsf_time(uint32_t interface)
{
    int64_t result = 0;

    if (g_ic.init_state <= 1)
        return 0;

    if (g_osi_funcs_p->_is_from_isr()) {
        struct wifi_ioctl_req req;
        memset(&req, 0, sizeof req);
        req.arg.bytes[0] = (uint8_t)interface;
        req.arg3.ptr = &result;
        (void)wifi_get_tsf_time_process(&req);
    } else {
        struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
        if (req != NULL) {
            req->cmd = WIFI_IOCTL_GET_TSF_TIME;
            req->handler = wifi_get_tsf_time_process;
            req->arg.bytes[0] = (uint8_t)interface;
            req->arg3.ptr = &result;
            req->arg.bytes[1] = 0;
            req->arg.bytes[2] = 0;
            req->arg2.u32 = 0;
            (void)ieee80211_ioctl(req);
        }
    }

    return result;
}
