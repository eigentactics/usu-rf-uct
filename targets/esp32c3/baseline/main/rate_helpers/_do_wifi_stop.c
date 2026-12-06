/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/funcs.h"
#include "core/wifi_menuconfig.h"

extern uint8_t g_rmac_scan_saved;
extern uint8_t g_rmac_scan_saved_mac[6];
extern void (*g_rmac_original_scan_cb)(void *, uint32_t);

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_sta_change_mac_internal(const uint8_t *, int);
extern void ieee80211_action_vendor_reset_seq_state(void);

/* The pinned object consumes this symbol's integer return in a0. */
extern int wifi_station_stop(void);

int _do_wifi_stop(uint8_t mode)
{
    int result = 0;

    if (g_ic.ic_ready != 1)
        return 0;

    if (mode == 1 || mode == 3) { /* WIFI_MODE_STA, WIFI_MODE_APSTA */
        if (g_wifi_menuconfig.privacy_enhancements != 0) {
            if (g_ic.mesh_enabled == 0) {
                void *timer = g_ic.rmac_timer;

                g_osi_funcs_p->_timer_disarm(timer);
                g_osi_funcs_p->_timer_done(timer);

                if (g_rmac_scan_saved != 0 && g_rmac_original_scan_cb != 0) {
                    wifi_log(1, 8, 4, "Stop during scan, firing user callback with FAIL");
                    wifi_sta_change_mac_internal(g_rmac_scan_saved_mac, 0);
                    g_rmac_original_scan_cb(0, 1);
                }

                g_rmac_scan_saved = 0;
                g_rmac_original_scan_cb = 0;
                ieee80211_action_vendor_reset_seq_state();

                for (unsigned i = 0; i < 5; ++i) {
                    const uint16_t zero = 0;
                    uint8_t *entry = g_ic.rmac_cache_mac[i];

                    memcpy(entry, &zero, sizeof zero);
                    memcpy(entry + 2, &zero, sizeof zero);
                    memcpy(entry + 4, &zero, sizeof zero);
                    g_ic.rmac_cache_valid[i] = 0;
                }
                g_ic.rmac_reset_pending = 0;
            }
        }

        result = wifi_station_stop();
        if (result != 0)
            wifi_log(1, 2, 4, "sta stop fail\n");
    }

    if (mode == 2 || mode == 3) { /* WIFI_MODE_AP, WIFI_MODE_APSTA */
        int (*ap_stop)(void) =
            (int (*)(void))net80211_funcs->wifi_softap_stop;

        result = ap_stop != 0 ? ap_stop() : 258;
        if (result != 0)
            wifi_log(1, 2, 4, "ap stop fail\n");
    }

    return result;
}
