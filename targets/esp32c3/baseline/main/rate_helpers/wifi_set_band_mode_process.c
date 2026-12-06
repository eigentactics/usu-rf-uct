/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int wifi_nvs_compare_cfg_diff(uint32_t, const void *);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);
extern uint8_t *chm_get_home_channel(void);
extern uint8_t *chm_get_current_channel(void);
extern int chm_get_band_from_chan(uint8_t);
extern int is_off_channel(void);
extern void _do_wifi_stop(uint8_t);
extern int _do_wifi_start(uint8_t);
extern void ieee80211_scan_deattach(void);
extern void chm_init(void *);
extern void ieee80211_scan_attach(void *);

#define NVS_BAND_MODE 62 /* "band_mode" */

/* arg.u8 is the new wifi_band_mode_t. */
int wifi_set_band_mode_process(void *arg)
{
    struct wifi_nvs *nvs = g_wifi_nvs;
    uint32_t requested = ((const struct wifi_ioctl_req *)arg)->arg.u8;
    uint32_t previous = nvs->band_mode;
    uint8_t wifi_mode = nvs->opmode;

    g_ic.band_mode = (uint8_t)requested;

    bool changed = requested != previous;
    if (!changed) {
        if (wifi_nvs_compare_cfg_diff(NVS_BAND_MODE, &requested) == 0)
            return wifi_nvs_commit();
        nvs = g_wifi_nvs;
    }

    uint8_t save_flag = g_ic.storage == 0;
    nvs->band_mode = requested;
    int result = wifi_nvs_set(NVS_BAND_MODE, requested, save_flag);
    if (result != 0)
        return result;
    if (!changed)
        return wifi_nvs_commit();

    wifi_log(1, 2, 3, "wifi set band mode, new band mode %d, old band mode %d",
             (unsigned)requested, (unsigned)previous);

    const struct net80211_vap *sta = net80211_sta_vap();
    struct net80211_vap *ap = net80211_ap_vap();
    /* The STA is connecting or connected, or a station is associated. */
    bool active = (wifi_mode & 0xfdU) == 1U &&
                  sta != NULL && sta->state != NET80211_S_INIT;

    if (wifi_mode == WIFI_MODE_AP || wifi_mode == WIFI_MODE_APSTA) {
        unsigned count = g_wifi_nvs->ap_max_conn;
        for (unsigned i = 1; i <= count && ap != NULL; ++i) {
            if (*net80211_ap_node_slot(ap, i) != NULL) {
                active = true;
                break;
            }
        }
    }

    bool keep_running = false;
    if (active) {
        if (previous == WIFI_BAND_MODE_2G_ONLY || previous == WIFI_BAND_MODE_5G_ONLY) {
            keep_running = (requested & previous) != 0;
        } else {
            int home_band = chm_get_band_from_chan(*chm_get_home_channel());
            int current_band = chm_get_band_from_chan(*chm_get_current_channel());

            if ((requested == WIFI_BAND_MODE_2G_ONLY || requested == WIFI_BAND_MODE_5G_ONLY) &&
                home_band == (int)requested &&
                (gScanStruct.ss_state & NET80211_SCAN_SS_RUNNING) == 0) {
                keep_running = is_off_channel() == 0 ||
                               current_band == home_band;
            }
        }
    }

    if (!keep_running) {
        _do_wifi_stop(wifi_mode);
        ieee80211_scan_deattach();
        chm_init(&g_ic);
        ieee80211_scan_attach(&g_ic);
        (void)_do_wifi_start(wifi_mode);
    }

    g_ic.beacon_update_pending = 1;
    return wifi_nvs_commit();
}
