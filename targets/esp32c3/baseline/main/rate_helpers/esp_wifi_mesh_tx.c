/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/wifi_defs.h"

extern int ieee80211_output_do(uint32_t, void *, uint32_t, uint32_t, void *);
extern int get_wifi_internal_state(int);

int esp_wifi_mesh_tx(uint8_t ifx, void *buf, uint16_t len)
{
    int rc = ieee80211_output_do(ifx, buf, len, 1u, NULL);

    /* ESP-WIFI-MESH status codes for the Wi-Fi errors (not named in ESP-IDF) */
    switch (rc) {
    case ESP_ERR_NO_MEM:
        return 84;
    case ESP_ERR_WIFI_NOT_STARTED:
    case ESP_ERR_WIFI_CONN:
        return 86;
    case ESP_ERR_WIFI_IF:
        return 85;
    case ESP_ERR_WIFI_STATE:
        return get_wifi_internal_state(ifx);
    case ESP_ERR_WIFI_POST:
        return 82;
    case ESP_ERR_WIFI_NOT_ASSOC:
        return 80;
    case ESP_ERR_WIFI_TX_DISALLOW:
        return 81;
    default:
        return rc;
    }
}
