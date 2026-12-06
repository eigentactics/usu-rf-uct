/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern uint8_t g_mesh_is_root;

extern void wifi_log(int, int, int, const char *, ...);
extern int pm_wake_up(void);
extern int pm_wake_done(void);
extern int cnx_sta_connect_cmd(uint8_t);

int ieee80211_sta_connect(void)
{
    struct net80211_vap *sta = net80211_sta_vap();
    if (sta == NULL) {
        wifi_log(1, 4, 4, "sta is null");
        return ESP_ERR_WIFI_CONN;
    }

    uint8_t status = sta->connect_status;
    if (status == 1) {
        wifi_log(1, 4, 1, "sta is connecting, return error");
        return ESP_ERR_WIFI_CONN;
    }
    if (status == 5) {
        wifi_log(1, 4, 2, "sta is connected, disconnect before connecting to new ap");
        return 0;
    }

    (void)pm_wake_up();
    wifi_log(1, 4, 4, "connect status %d -> %d", (int)net80211_sta_vap()->connect_status, 0);
    net80211_sta_vap()->connect_status = 0;

    const struct wifi_nvs *nvs = g_wifi_nvs;
    uint32_t ssid_len;
    memcpy(&ssid_len, nvs->sta_ssid, sizeof ssid_len);
    if ((uint32_t)(ssid_len + 1u) <= 1u) { /* 0 or 0xffffffff */
        (void)pm_wake_done();
        wifi_log(1, 4, 4, "sta_connect: invalid ssid");
        return ESP_ERR_WIFI_SSID;
    }

    uint8_t channel = 0;
    if (g_ic.mesh_enabled != 0 && g_mesh_is_root == 0) {
        uint8_t configured_channel = nvs->sta_chan;
        if (configured_channel <= 14)
            channel = configured_channel;
    }

    int result = cnx_sta_connect_cmd(channel);
    if (result != 0)
        (void)pm_wake_done();

    return result;
}
