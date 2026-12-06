/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/config.h"

extern int chm_get_current_band(void);
extern void ieee80211_protocol_attach(void *, uint8_t, uint32_t);
extern void chm_set_snd_chan(void *);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);

/*
 * interface: 0 = STA, 1 = SoftAP; bw: 1 = HT20, 2 = HT40 (wifi_bandwidth_t).
 * Only the 2.4 GHz entries ([0]) of the per-band arrays are used.
 */
int ieee80211_set_phy_bw(uint32_t interface, uint8_t bw, uint32_t band)
{
    struct net80211_vap *ap = net80211_ap_vap();
    struct net80211_vap *sta = net80211_sta_vap();
    int current_band = chm_get_current_band();

    if (interface == 0) {
        if (g_ic.sta_phybw[0] != bw) {
            g_ic.sta_phybw[0] = bw;
            if ((uint32_t)current_band == band)
                ieee80211_protocol_attach(sta, (uint8_t)current_band,
                                          g_ic.sta_phymode[0]);
        }
    } else if (interface == 1 && g_ic.ap_phybw[0] != bw) {
        g_ic.ap_phybw[0] = bw;
        if (ap != 0 && (uint32_t)current_band == band) {
            if (bw == 2) {
                int copied = 0;

                ieee80211_protocol_attach(ap, (uint8_t)current_band,
                                          g_ic.ap_phymode[0]);
                if (sta != 0) {
                    /* Follow the STA's secondary channel when it is valid for the primary. */
                    uint8_t secondary = sta->chan[1];
                    if ((secondary == 1 &&
                         (uint8_t)(sta->chan[0] - 1) <= 8) ||
                        (secondary == 2 &&
                         (uint8_t)(sta->chan[0] - 5) <= 8)) {
                        ap->chan[1] = secondary;
                        copied = 1;
                    }
                }
                if (!copied)
                    chm_set_snd_chan(ap->chan);
            } else if (bw == 1) {
                ap->chan[1] = 0;
            }

            uint8_t secondary = ap->chan[1];
            uint8_t persist = (g_ic.storage == 0);
            g_wifi_nvs->ap_sndchan = secondary;

            int result = wifi_nvs_set(WIFI_NVS_ITEM_AP_SNDCHAN, secondary, persist);
            if (result != 0)
                return result;

            result = wifi_nvs_commit();
            if (result != 0)
                return result;
        }
    }

    g_ic.beacon_update_pending = 1;
    return 0;
}
