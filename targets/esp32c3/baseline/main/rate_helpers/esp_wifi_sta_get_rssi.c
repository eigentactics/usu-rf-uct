/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern uint8_t wifi_sta_get_rssi_ic[] __asm__("g_ic");
extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);

int esp_wifi_sta_get_rssi(int *rssi)
{
    if (rssi == 0)
        return 258;

    (void)wifi_api_lock();

    const uint8_t *sta;
    memcpy(&sta,
           wifi_sta_get_rssi_ic + offsetof(struct ieee80211com, sta_vif),
           sizeof sta);

    int result = -1;
    if (sta != 0) {
        const int8_t *peer;
        memcpy(&peer, sta + offsetof(struct net80211_vap, bss), sizeof peer);
        if (peer != 0) {
            *rssi = peer[offsetof(struct net80211_node, report_rssi)];
            result = 0;
        }
    }

    (void)wifi_api_unlock();
    return result;
}
