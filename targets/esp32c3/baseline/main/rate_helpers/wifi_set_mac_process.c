/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

extern void _do_wifi_stop(uint8_t);
extern int _do_wifi_start(uint8_t);

int wifi_set_mac_process(void *arg)
{
    const uint8_t *request = arg;
    uint8_t interface = request[8];
    if (interface > 1u)
        return ESP_ERR_INVALID_ARG;
    const uint8_t *mac = request + 20;
    if ((mac[0] & 1u) != 0u)
        return ESP_ERR_WIFI_MAC;
    uint8_t mode = g_wifi_nvs->opmode;
    uint8_t *current_mac;
    const uint8_t *other_mac;
    uint8_t selector;
    if (interface == 0u) { /* WIFI_IF_STA */
        if ((mode & 0xfdu) != 1u) /* WIFI_MODE_STA or WIFI_MODE_APSTA */
            return ESP_ERR_WIFI_MODE;
        current_mac = g_ic.sta_mac;
        other_mac = g_ic.ap_mac;
        selector = 1;
    } else { /* WIFI_IF_AP */
        if (mode != 2u && mode != 3u)
            return ESP_ERR_WIFI_MODE;
        current_mac = g_ic.ap_mac;
        other_mac = g_ic.sta_mac;
        selector = 2;
    }
    if (memcmp(current_mac, mac, 6) == 0)
        return 0;
    if (memcmp(other_mac, mac, 6) == 0)
        return ESP_ERR_WIFI_MAC;
    _do_wifi_stop(selector);
    memcpy(current_mac, mac, 6);
    (void)_do_wifi_start(selector);
    return 0;
}
