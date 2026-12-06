/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/vap.h"
#include "core/wifi_menuconfig.h"

extern uint8_t g_rmac_scan_saved;
extern uint8_t g_rmac_scan_saved_mac[6];
extern int ieee80211_sta_is_connected(void);
extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_sta_change_mac_internal(const uint8_t *, int);
extern void wifi_check_and_handle_rmac_timer_pending(void);

void wifi_scan_restore_random_mac(void)
{
    if (g_rmac_scan_saved == 0)
        return;
    const struct net80211_vap *sta = net80211_sta_vap();
    if (sta != NULL) {
        int connected = ieee80211_sta_is_connected();
        uint8_t status = sta->connect_status;
        uint32_t state;
        memcpy(&state, &sta->state, sizeof state);
        if (connected != 0 || status == 1 || state != NET80211_S_INIT) {
            wifi_log(1, 4, 4, "Scan done but connection active (state=%d, status=%d), skip MAC restore", (int)state, (int)status);
            return;
        }
    }
    wifi_sta_change_mac_internal(g_rmac_scan_saved_mac, 0);
    wifi_log(1, 4, 4, "Restored MAC after scan: %02x:%02x:%02x:%02x:%02x:%02x",
             (unsigned int)g_rmac_scan_saved_mac[0],
             (unsigned int)g_rmac_scan_saved_mac[1],
             (unsigned int)g_rmac_scan_saved_mac[2],
             (unsigned int)g_rmac_scan_saved_mac[3],
             (unsigned int)g_rmac_scan_saved_mac[4],
             (unsigned int)g_rmac_scan_saved_mac[5]);
    if (g_wifi_menuconfig.privacy_enhancements != 0 && g_ic.mesh_enabled == 0)
        wifi_check_and_handle_rmac_timer_pending();
    g_rmac_scan_saved = 0;
}
