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

extern int wifi_set_scan_params_process(void *);

#define SCAN_PARAMS_SIZE 16         /* sizeof(wifi_scan_default_params_t) */

/*
 * With parameters, the request is allocated 16 bytes longer (40) and the
 * copy starts at +20 (arg3); arg.u16 says whether to reset to defaults.
 */
int esp_wifi_set_scan_parameters(const void *params)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(
        params != NULL ? sizeof *req + SCAN_PARAMS_SIZE : sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_SCAN_PARAMS;
    req->handler = wifi_set_scan_params_process;
    req->arg.u16 = (uint16_t)(params == NULL);
    req->arg.bytes[2] = 0;
    req->arg2.u32 = 0;

    union wifi_ioctl_arg *payload = &req->arg3;
    if (params != NULL) {
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(payload, params, SCAN_PARAMS_SIZE);
    } else {
        payload->u32 = 0;
    }

    return ieee80211_ioctl(req);
}
