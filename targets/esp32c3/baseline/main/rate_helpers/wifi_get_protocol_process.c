/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

/* Maps the stored phy mode to a WIFI_PROTOCOL_11B/11G/11N/LR (1/2/4/8) bitmap. */
int wifi_get_protocol_process(void *arg)
{
    const uint8_t *request = arg;
    uint8_t interface = request[8];
    uint8_t *out;
    uint8_t mode;
    uint8_t lowrate;
    uint8_t protocol;
    memcpy(&out, request + 12, sizeof out);
    switch (interface) {
    case 0: /* WIFI_IF_STA */
        mode = g_wifi_nvs->sta_phym;
        lowrate = g_wifi_nvs->sta_lowrate;
        break;
    case 1: /* WIFI_IF_AP */
        mode = g_wifi_nvs->ap_phym;
        lowrate = g_wifi_nvs->ap_lowrate;
        break;
    default:
        return ESP_ERR_INVALID_ARG;
    }
    if (out == 0)
        return 0;
    switch (mode) {
    case 1:
        protocol = lowrate ? 9 : 1;
        break;
    case 2:
        protocol = lowrate ? 11 : 3;
        break;
    case 3:
        protocol = lowrate ? 15 : 7;
        break;
    case 4:
        protocol = lowrate ? 8 : 0;
        break;
    default:
        protocol = 0;
        break;
    }
    *out = protocol;
    return 0;
}
