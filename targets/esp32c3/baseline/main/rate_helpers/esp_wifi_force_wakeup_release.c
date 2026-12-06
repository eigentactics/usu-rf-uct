/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_force_wakeup_process(void *);

/* Request: arg.u8 is 1 to acquire, 0 to release. */
int esp_wifi_force_wakeup_release(void)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);

    /* The retail wrapper ignores both allocation failure and the result. */
    if (req != NULL) {
        req->handler = wifi_force_wakeup_process;
        req->cmd = WIFI_IOCTL_FORCE_WAKEUP;
        req->arg.u8 = 0;
        (void)ieee80211_ioctl(req);
    }

    return ESP_OK;
}
