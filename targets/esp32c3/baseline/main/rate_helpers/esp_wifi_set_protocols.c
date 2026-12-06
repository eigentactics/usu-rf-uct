/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int wifi_set_protocol_process(void *);

/* wifi_protocols_t, esp_wifi_types_generic.h */
struct wifi_protocols {
    uint16_t ghz_2g;
    uint16_t ghz_5g;
};

/* Request: as esp_wifi_set_protocol (interface, PHY mode, LR enabled). */
int esp_wifi_set_protocols(uint32_t interface, const void *protocols)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;
    if (protocols == NULL)
        return ESP_ERR_INVALID_ARG;

    const struct wifi_protocols *input = protocols;
    if (input->ghz_5g != 0) {
        wifi_log(1, 3, 1, "5G is not supported, can not set wifi protocol of 5G band");
        return ESP_ERR_NOT_SUPPORTED;
    }

    uint16_t protocol_2g = input->ghz_2g;
    if (protocol_2g == 0) {
        wifi_log(1, 3, 1, "invalid wifi protocol bitmap");
        return ESP_ERR_INVALID_ARG;
    }

    uint8_t mode = 0;
    uint8_t lr = 0;
    if (g_wifi_nvs->band_mode & WIFI_BAND_MODE_2G_ONLY) {
        if (protocol_2g & 0xffb0u) {
            wifi_log(1, 3, 1, "2g: invalid wifi protocol bitmap:0x%x", (unsigned)protocol_2g);
            return ESP_ERR_INVALID_ARG;
        }
        if (protocol_2g & WIFI_PROTOCOL_11AX) {
            wifi_log(1, 3, 1, "unsupport wifi protocol");
            return ESP_ERR_INVALID_ARG;
        }

        if (protocol_2g & WIFI_PROTOCOL_11N)
            mode = 3;
        else if (protocol_2g & WIFI_PROTOCOL_11G)
            mode = 2;
        else if (protocol_2g & WIFI_PROTOCOL_11B)
            mode = 1;
        else if (protocol_2g == WIFI_PROTOCOL_LR)
            mode = 4;

        lr = (protocol_2g & WIFI_PROTOCOL_LR) != 0;
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_PROTOCOL;
    req->arg.bytes[0] = (uint8_t)interface;
    req->arg.bytes[1] = mode;
    req->arg.bytes[2] = lr;
    req->handler = wifi_set_protocol_process;
    req->arg2.u32 = 0;

    return ieee80211_ioctl(req);
}
