/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int esp_mesh_map_deauth(uint8_t *, uint32_t);
extern int wifi_ap_remove_sta_node_process(void *);

/*
 * Request: arg.bytes[2] the reason code, arg2 the station address.
 * Mesh builds route the call through esp_mesh_map_deauth instead.
 */
int esp_wifi_ap_deauth_internal(uint8_t *addr, uint32_t reason)
{
    if (g_ic.mesh_enabled != 0)
        return esp_mesh_map_deauth(addr, reason);

    if (addr == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);

    /* The retail wrapper ignores both allocation failure and the result. */
    if (req == NULL)
        return ESP_OK;

    req->cmd = WIFI_IOCTL_AP_REMOVE_STA_NODE;
    req->handler = wifi_ap_remove_sta_node_process;
    req->arg.u16 = 0;
    req->arg.bytes[2] = (uint8_t)reason;
    req->arg2.ptr = addr;
    (void)ieee80211_ioctl(req);
    return ESP_OK;
}
