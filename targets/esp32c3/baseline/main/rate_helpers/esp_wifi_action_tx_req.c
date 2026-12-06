/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/offchan.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_action_tx_process(void *);

/*
 * Validate a public wifi_action_tx_req_t and hand it to
 * wifi_action_tx_process() through the ioctl queue (as arg3).
 */
int esp_wifi_action_tx_req(struct offchan_action_tx_req *request)
{
    static const char name[] = "esp_wifi_action_tx_req";

    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (request == NULL)
        return ESP_ERR_INVALID_ARG;

    /* The retail code reads the interface a byte at a time. */
    const uint8_t *ifx = (const uint8_t *)&request->ifx;
    uint32_t iface = (uint32_t)ifx[0]
                   | ((uint32_t)ifx[1] << 8)
                   | ((uint32_t)ifx[2] << 16)
                   | ((uint32_t)ifx[3] << 24);
    if (iface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;

    /* AP needs WIFI_MODE_AP or APSTA, STA needs WIFI_MODE_STA or APSTA. */
    uint32_t mode = g_wifi_nvs->opmode;
    if ((iface == WIFI_IF_AP && iface < mode - UINT32_C(WIFI_MODE_AP)) ||
        (iface == WIFI_IF_STA && (mode & UINT32_C(253)) != WIFI_MODE_STA)) {
        wifi_log(1, 2, 1, "%s: Interface %d not available in mode %d",
                 name, (int)iface, (int)mode);
        return ESP_ERR_WIFI_MODE;
    }

    const uint8_t zero_mac[6] = {0};
    int (*volatile compare)(const void *, const void *, size_t) = memcmp;
    if (compare(request->dest_mac, zero_mac, sizeof zero_mac) == 0) {
        wifi_log(1, 2, 1, "%s: Destination MAC address cannot be all zeros",
                 name);
        return ESP_ERR_INVALID_ARG;
    }

    struct wifi_ioctl_req *buffer = g_osi_funcs_p->_wifi_zalloc(sizeof *buffer);
    if (buffer == NULL)
        return ESP_ERR_NO_MEM;

    /* Volatile stores keep the retail store order. */
    volatile struct wifi_ioctl_req *req = buffer;
    req->cmd = WIFI_IOCTL_ACTION_TX;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg3.ptr = request;
    req->handler = wifi_action_tx_process;
    req->arg2.u32 = 0;

    return ieee80211_ioctl(buffer);
}
