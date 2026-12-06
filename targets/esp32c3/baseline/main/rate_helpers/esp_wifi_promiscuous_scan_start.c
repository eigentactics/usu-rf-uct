/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_scan_start_process(void *);

#define SCAN_CONFIG_SIZE 44         /* sizeof(wifi_scan_config_t) */

/*
 * The same request as esp_wifi_scan_start (68 bytes with a configuration
 * copied to +20), but arg2 carries the caller's scan-done callback and no scan ID or
 * started check is involved.
 */
/*
 * a1 is the scan-done callback (ESP-IDF esp_scan.c/esp_wps.c: scan_done_cb_t;
 * sc_system_init_done passes sc_wifi_scan_done). Retail stores it whole at
 * req+12 (`sw s1,12(a0)`); arity-crossarchive-01 wifi.
 */
typedef void (*scan_done_cb_t)(void);

int esp_wifi_promiscuous_scan_start(const void *config, scan_done_cb_t scan_done_cb)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(
        config != NULL ? sizeof *req + SCAN_CONFIG_SIZE : sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SCAN_START;
    req->handler = wifi_scan_start_process;
    req->arg.u16 = (config == NULL);
    req->arg.bytes[2] = 0;
    req->arg2.ptr = (void *)scan_done_cb;

    if (config != NULL) {
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(&req->arg3, config, SCAN_CONFIG_SIZE);
    } else {
        req->arg3.u32 = 0;
    }

    return ieee80211_ioctl(req);
}
