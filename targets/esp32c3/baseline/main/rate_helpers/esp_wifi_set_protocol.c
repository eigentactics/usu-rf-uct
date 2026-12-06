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

/*
 * Request: arg.bytes[0] interface, [1] 2.4 GHz PHY mode (1 = 11b,
 * 2 = 11bg, 3 = 11bgn, 4 = LR only; 0 unless band mode is 2.4 GHz only),
 * [2] LR enabled.
 */
int esp_wifi_set_protocol(uint32_t interface, uint8_t protocol)
{
    uint8_t mode = 0;
    uint8_t lr = 0;

    if ((protocol & (WIFI_PROTOCOL_11A | WIFI_PROTOCOL_11AC)) != 0) {
        wifi_log(1, 3, 1, "this chip do not support 5G, please use 2G protocol");
        return ESP_ERR_INVALID_ARG;
    }

    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;

    if (g_wifi_nvs->band_mode == WIFI_BAND_MODE_2G_ONLY) {
        switch (protocol) {
        case WIFI_PROTOCOL_11B:
        case WIFI_PROTOCOL_11B | WIFI_PROTOCOL_LR:
            mode = 1;
            break;
        case WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G:
        case WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_LR:
            mode = 2;
            break;
        case WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N:
        case WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR:
            mode = 3;
            break;
        case WIFI_PROTOCOL_LR:
            mode = 4;
            break;
        default:
            return ESP_ERR_INVALID_ARG;
        }
        lr = (protocol & WIFI_PROTOCOL_LR) != 0;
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
