/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_coex_pwr_process(void *);

int esp_wifi_coex_pwr_configure(uint8_t power)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);

    /* The retail wrapper ignores both allocation failure and the result. */
    if (req != NULL) {
        req->handler = wifi_coex_pwr_process;
        req->cmd = WIFI_IOCTL_COEX_PWR;
        req->arg.u8 = power;
        (void)ieee80211_ioctl(req);
    }

    return ESP_OK;
}
