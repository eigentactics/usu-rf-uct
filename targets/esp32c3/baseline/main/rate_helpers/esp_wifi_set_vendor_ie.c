/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_vnd_ie_process(void *);

/*
 * Request: arg.bytes[0] enable, [1] wifi_vendor_ie_type_t, [2]
 * wifi_vendor_ie_id_t, arg2 the caller's vendor_ie_data_t.
 */
int esp_wifi_set_vendor_ie(uint8_t enable, uint32_t type, uint32_t index,
                           const void *ie)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_VND_IE;
    req->arg.bytes[0] = enable;
    req->arg.bytes[1] = (uint8_t)type;
    req->arg.bytes[2] = (uint8_t)index;
    req->arg2.cptr = ie;
    req->handler = wifi_set_vnd_ie_process;
    return ieee80211_ioctl(req);
}
