/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_tbtt_quick_wake_configure_process(void *);

int esp_wifi_tbtt_quick_wake_configure(uint8_t value)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);

    /* The retail wrapper ignores both allocation failure and the result. */
    if (req != NULL) {
        req->handler = wifi_tbtt_quick_wake_configure_process;
        req->cmd = WIFI_IOCTL_TBTT_QUICK_WAKE_CONFIGURE;
        req->arg.u8 = value;
        (void)ieee80211_ioctl(req);
    }

    return ESP_OK;
}
