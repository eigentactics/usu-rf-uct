/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_max_tpw(void *);

/* esp_wifi_set_max_tx_power accepts [8, 84] in 0.25 dBm units (esp_wifi.h). */
#define WIFI_MAX_TX_POWER_MIN 8
#define WIFI_MAX_TX_POWER_MAX 84

int esp_wifi_set_max_tx_power(int8_t power)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    if (power < WIFI_MAX_TX_POWER_MIN || power > WIFI_MAX_TX_POWER_MAX)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->handler = wifi_set_max_tpw;
    req->cmd = WIFI_IOCTL_SET_MAX_TPW;
    req->arg.u8 = (uint8_t)power;
    return ieee80211_ioctl(req);
}
