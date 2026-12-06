/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include "net80211/ic.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern uint8_t g_rmac_scan_saved;
extern uint8_t g_rmac_scan_saved_mac[6];
extern void (*g_rmac_original_scan_cb)(void *, uint32_t);

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_sta_change_mac_internal(const uint8_t *, int);
extern int scan_cancel(void);

int wifi_scan_stop_process(void *arg)
{
    const struct net80211_vap *sta = net80211_sta_vap();
    int result;

    (void)arg;
    if (sta != NULL && sta->connect_status == 1) {
        wifi_log(1, 11, 1, "sta is connecting, cannot stop scan process");
        return ESP_ERR_WIFI_STATE;
    }

    if (g_rmac_scan_saved != 0) {
        wifi_log(1, 8, 4, "Scan stop during random MAC scan, restoring MAC");
        wifi_sta_change_mac_internal(g_rmac_scan_saved_mac, 0);
    }

    g_rmac_scan_saved = 0;
    result = scan_cancel();
    g_rmac_original_scan_cb = NULL;
    wifi_log(1, 11, 4, "stop scan");

    return g_ic.mesh_enabled != 0 ? result : 0;
}
