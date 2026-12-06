/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

/*
 * WIFI_IOCTL_GET_PROTOCOLS: arg.u8 is the interface, arg2.ptr the
 * uint16_t protocol bitmap to fill (WIFI_PROTOCOL_*). The stored phy mode
 * ("sta.phym"/"ap.phym") maps to 11b, 11bg or 11bgn; "sta.lowrate" /
 * "ap.lowrate" adds LR.
 */
int wifi_get_protocols_process(void *arg)
{
    const struct wifi_ioctl_req *request = arg;
    uint8_t interface = request->arg.u8;
    uint16_t *output;
    uint8_t mode;
    uint8_t extra;
    uint16_t protocols;

    memcpy(&output, &request->arg2, sizeof output);

    switch (interface) {
    case WIFI_IF_STA:
        mode = g_wifi_nvs->sta_phym;
        extra = g_wifi_nvs->sta_lowrate;
        break;
    case WIFI_IF_AP:
        mode = g_wifi_nvs->ap_phym;
        extra = g_wifi_nvs->ap_lowrate;
        break;
    default:
        return ESP_ERR_INVALID_ARG;
    }

    if (output == NULL)
        return 0;

    switch (mode) {
    case 1:
        protocols = WIFI_PROTOCOL_11B;
        break;
    case 2:
        protocols = WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G;
        break;
    case 3:
        protocols = WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N;
        break;
    case 4:
        protocols = 0;
        break;
    default:
        *output = 0;
        return 0;
    }

    if (extra != 0)
        protocols |= WIFI_PROTOCOL_LR;

    *output = protocols;
    return 0;
}
