/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vap.h"
#include "core/wifi_menuconfig.h"

extern uint8_t s_wifi_stop_in_progress;
extern uint8_t g_rmac_scan_saved;
extern int ieee80211_espnow_get_init_flag(void);
extern int ieee80211_sta_is_connected(void);
extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_sta_set_random_macaddr(void);
extern void wifi_set_rmac_timer(uint32_t);

void esp_sta_reset_rmac_process(void *arg)
{
    (void)arg;
    if (g_ic.init_state == 0 ||
        s_wifi_stop_in_progress != 0 ||
        g_wifi_menuconfig.privacy_enhancements == 0 ||
        g_ic.mesh_enabled != 0) {
        return;
    }
    const struct net80211_vap *sta = net80211_sta_vap();
    if (ieee80211_espnow_get_init_flag() != 0) {
        wifi_log(1, 4, 4, "ESP-NOW active, skip MAC reset");
        wifi_set_rmac_timer(g_wifi_menuconfig.rmac_auto_reset_int);
        return;
    }
    if (g_rmac_scan_saved != 0) {
        wifi_log(1, 8, 4, "Scan with random MAC in progress, defer MAC reset and set pending flag");
        g_ic.rmac_reset_pending = 1;
        return;
    }
    if (sta != 0) {
        int connected = ieee80211_sta_is_connected();
        uint8_t status = sta->connect_status;
        uint32_t state = *(const volatile uint32_t *)&sta->state;
        if (connected != 0 || status == 1 || state != NET80211_S_INIT) {
            wifi_log(1, 4, 4, "Connection active (state=%d, status=%d), defer MAC reset and set pending flag", (int)state, (int)status);
            g_ic.rmac_reset_pending = 1;
            return;
        }
    }
    wifi_sta_set_random_macaddr();
    uint32_t interval = g_wifi_menuconfig.rmac_auto_reset_int;
    /* Retail clears all five cache-valid flags and the pending flag together. */
    for (unsigned i = 0; i < 5; ++i)
        g_ic.rmac_cache_valid[i] = 0;
    g_ic.rmac_reset_pending = 0;
    wifi_set_rmac_timer(interval);
}
