/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_mac_process(void *);

#define MAC_LEN 6

/*
 * Request: arg.bytes[0] interface; the request is allocated six bytes
 * longer (30) and carries the MAC address at +20 (arg3 onward).
 */
int esp_wifi_set_mac(uint32_t interface, const uint8_t *mac)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;
    if (mac == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req + MAC_LEN);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_MAC;
    req->arg.bytes[0] = (uint8_t)interface;
    req->handler = wifi_set_mac_process;
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;
    req->arg2.u32 = 0;

    /* Keep the external memcpy call even with a constant length. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(&req->arg3, mac, MAC_LEN);

    return ieee80211_ioctl(req);
}
