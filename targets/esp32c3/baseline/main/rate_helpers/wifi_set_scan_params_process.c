/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void scan_reset_default_app_params(void);
extern int wifi_sta_set_scan_default_params(void *);

/*
 * arg.u8 selects a reset to the defaults; otherwise the caller's scan
 * parameters were copied into the request at +20 (arg3).
 */
int wifi_set_scan_params_process(void *arg)
{
    struct wifi_ioctl_req *req = arg;
    uint8_t mode = g_wifi_nvs->opmode;
    uint8_t reset = req->arg.u8;

    if ((mode & 0xfdu) != 1u) { /* not STA or APSTA */
        wifi_log(1, 11, 1, "Currently, we do not not support AP mode scan");
        return ESP_ERR_NOT_SUPPORTED;
    }

    if (g_ic.sta_vif == NULL) {
        wifi_log(1, 10, 1, "Station not started yet");
        return -1;
    }

    wifi_log(1, 10, 4, "Start wifi set scan parameters process");
    if (reset != 0) {
        scan_reset_default_app_params();
        return 0;
    }

    return wifi_sta_set_scan_default_params(&req->arg3);
}
