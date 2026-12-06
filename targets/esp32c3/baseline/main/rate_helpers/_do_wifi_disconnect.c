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

extern void ieee80211_empty_txq(int);
extern int ieee80211_sta_disconnect(void);
extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_event_post(int, const void *, uint32_t);
extern void wifi_set_rx_policy(uint32_t);

int _do_wifi_disconnect(void)
{
    const struct wifi_nvs *nvs = g_wifi_nvs;
    uint32_t initial_mesh = g_ic.mesh_enabled;

    if ((nvs->opmode & 0xfdu) != 1u) /* not STA or APSTA */
        return initial_mesh != 0 ? -1 : 0;

    ieee80211_empty_txq(0);

    struct net80211_vap *sta = net80211_sta_vap();
    if (sta->state == NET80211_S_INIT && sta->connect_status != 0) {
        wifi_log(1, 4, 4, "connect status %d -> %d", (int)sta->connect_status, 0);
        net80211_sta_vap()->connect_status = 0;

        if (g_ic.mesh_enabled == 0) {
            struct wifi_event_sta_disconnected event;
            uint32_t ssid_len;

            event.rssi = -128;
            memset(event.bssid, 0, sizeof event.bssid);
            memcpy(event.ssid, nvs->sta_ssid + 4, sizeof event.ssid);
            memcpy(&ssid_len, nvs->sta_ssid, sizeof ssid_len);
            event.ssid_len = (uint8_t)ssid_len;
            event.reason = WIFI_REASON_STA_LEAVING;

            wifi_log(1, 5, 4, "Send disconnect event, disconnect during connect, reason=%d", WIFI_REASON_STA_LEAVING);
            wifi_event_post(NET80211_WIFI_EVENT_STA_DISCONNECTED, &event, sizeof event);
        }
    }

    int result = ieee80211_sta_disconnect();
    wifi_log(1, 12, 4, "filter: set rx policy=%d", 7);
    wifi_set_rx_policy(7);

    return g_ic.mesh_enabled != 0 && result != 0 ? -1 : 0;
}
