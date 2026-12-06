/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_send_mgmt_frame(void *);

/*
 * The caller's frame request: interface at +0, payload length at +8,
 * a 20-byte header followed by the payload.
 */
#define MGMT_REQ_HEADER_SIZE 20u

/*
 * The request is a wifi_ioctl_req followed by a copy of the whole frame
 * request (header and payload) from +20 (arg3) onward; arg.bytes[0] is
 * the interface. The allocation keeps four spare bytes, as retail does.
 */
int esp_wifi_send_mgmt_frm_internal(uint32_t *request)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (request == NULL)
        return ESP_ERR_INVALID_ARG;

    uint32_t interface = request[0];
    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;

    /* AP needs WIFI_MODE_AP or APSTA, STA needs WIFI_MODE_STA or APSTA. */
    uint32_t mode = g_wifi_nvs->opmode;
    if ((interface == WIFI_IF_AP && mode - WIFI_MODE_AP > 1u) ||
        (interface == WIFI_IF_STA && (mode & 0xfdu) != WIFI_MODE_STA)) {
        wifi_log(1u, 2u, 1u, "%s: Interface %d not available in mode %d",
                 "esp_wifi_send_mgmt_frm_internal",
                 (int)interface, (int)mode);
        return ESP_ERR_WIFI_MODE;
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(
        (size_t)(request[2] + sizeof(struct wifi_ioctl_req) + MGMT_REQ_HEADER_SIZE));
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SEND_MGMT_FRAME;
    req->handler = wifi_send_mgmt_frame;
    uint32_t current_interface = request[0];
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;
    req->arg.bytes[0] = (uint8_t)current_interface;
    uint32_t length = request[2];
    req->arg2.u32 = 0;
    memcpy(&req->arg3, request, (size_t)(length + MGMT_REQ_HEADER_SIZE));

    return ieee80211_ioctl(req);
}
