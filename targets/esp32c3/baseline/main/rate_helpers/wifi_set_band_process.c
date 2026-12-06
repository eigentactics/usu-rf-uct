/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern int chm_get_current_band(void);
extern void chm_set_home_channel(const uint8_t *);
extern void chm_set_current_channel(const uint8_t *);
extern void wifi_log(int, int, int, const char *, ...);

/* arg.u8 is the new wifi_band_t. */
int wifi_set_band_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    const uint8_t mode = g_wifi_nvs->opmode;
    const uint8_t band = req->arg.u8;
    struct net80211_vap *const sta = net80211_sta_vap();
    struct net80211_vap *const ap = net80211_ap_vap();
    const uint8_t scan_state = gScanStruct.ss_state;

    if (chm_get_current_band() == band)
        return 0;

    bool sta_ready = false;
    if (mode == WIFI_MODE_STA || mode == WIFI_MODE_APSTA) {
        sta_ready = sta == NULL ||
                    (sta->state == NET80211_S_INIT &&
                     (scan_state & NET80211_SCAN_SS_RUNNING) == 0);
    }

    bool ap_ready = false;
    if (mode == WIFI_MODE_AP || mode == WIFI_MODE_APSTA) {
        const unsigned count = g_wifi_nvs->ap_max_conn;
        bool has_entry = false;

        if (ap != NULL) {
            for (unsigned i = 0; i < count; ++i) {
                if (*net80211_ap_node_slot(ap, i + 1u) != NULL)
                    has_entry = true;
            }
        }

        ap_ready = !has_entry;
    }

    if (!(mode == WIFI_MODE_NULL ||
          (mode == WIFI_MODE_STA && sta_ready) ||
          (mode == WIFI_MODE_AP && ap_ready) ||
          (mode == WIFI_MODE_APSTA && sta_ready && ap_ready))) {
        wifi_log(1, 2, 2, "STA is scanning or connecting, or AP has connected with external STAs, cannot set band\n");
        return -1;
    }

    _Alignas(uint16_t) uint8_t channel[2] = {0, 0};
    const int current_band = chm_get_current_band();
    wifi_log(1, 2, 3, "wifi set band, new band %d, old band %d",
             (int)band, current_band);

    if (mode == WIFI_MODE_AP || mode == WIFI_MODE_APSTA) {
        const struct wifi_nvs *nvs = g_wifi_nvs;
        if (band == WIFI_BAND_2G) {
            channel[0] = nvs->ap_chan;
            if (nvs->ap_phym == 3 && nvs->ap_phybw == WIFI_BW40)
                channel[1] = nvs->ap_sndchan;
        } else {
            channel[0] = nvs->ap_chan5g;
            if (nvs->ap_phym5g == 3 && nvs->ap_phybw5g == WIFI_BW40)
                channel[1] = nvs->ap_sndchan5g;
        }
    } else {
        channel[0] = band == WIFI_BAND_5G ? 36 : 1;
    }

    chm_set_home_channel(channel);
    chm_set_current_channel(channel);
    if (ap != NULL)
        memcpy(ap->chan, channel, sizeof channel);

    return 0;
}
