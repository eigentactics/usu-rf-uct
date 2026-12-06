/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <inttypes.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

extern struct wifi_nvs *wifi_nvs_get(void);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_compare_cfg_diff(uint32_t, const void *);
extern int wifi_nvs_commit(void);
extern int chm_get_current_band(void);
extern void ieee80211_protocol_attach(void *, uint32_t, uint32_t);
extern void wifi_log(int, int, int, const char *, ...);

/* NVS item IDs from wifi_nvs_cfg_init(). */
#define NVS_STA_PHYM    10   /* "sta.phym" */
#define NVS_AP_PHYM     31   /* "ap.phym" */
#define NVS_STA_LOWRATE 71   /* "sta.lowrate" */
#define NVS_AP_LOWRATE  72   /* "ap.lowrate" */

/*
 * iface: 0 = STA, 1 = SoftAP. secondary is the low-rate option that
 * esp_wifi_set_protocol() passes; it is stored only for the 2.4 GHz band.
 */
int ieee80211_set_phy_mode(uint32_t iface, uint32_t band,
                           uint32_t protocol, uint8_t secondary)
{
    struct wifi_nvs *nvs = wifi_nvs_get();
    struct net80211_vap *sta = net80211_sta_vap();
    struct net80211_vap *ap = net80211_ap_vap();
    uint32_t current_band = (uint32_t)chm_get_current_band();
    int secondary_changed = 0;

    if (band == 1 && iface <= 1) {
        uint32_t key = iface == 0 ? NVS_STA_LOWRATE : NVS_AP_LOWRATE;
        if ((iface == 0 ? g_wifi_nvs->sta_lowrate : g_wifi_nvs->ap_lowrate) != secondary) {
            uint8_t save = g_ic.storage == 0;
            *(iface == 0 ? &nvs->sta_lowrate : &nvs->ap_lowrate) = secondary;
            (void)wifi_nvs_set(key, secondary, save);
            secondary_changed = 1;
        }
    }

    const struct wifi_nvs *logged_nvs = g_wifi_nvs;
    int ap_protocol = logged_nvs->ap_phym;
    int sta_protocol = logged_nvs->sta_phym;
    wifi_log(1, 1, 3,
             "ifx:%d, phymode(new:%d, sta nvs: %d ap nvs: %d)",
             iface, protocol, sta_protocol, ap_protocol);

    if (iface <= 1) {
        uint8_t *nvs_phym = iface == 0 ? &nvs->sta_phym : &nvs->ap_phym;
        uint8_t *ic_phymode = iface == 0 ? &g_ic.sta_phymode[0] : &g_ic.ap_phymode[0];
        uint32_t key = iface == 0 ? NVS_STA_PHYM : NVS_AP_PHYM;
        struct net80211_vap *vif = iface == 0 ? sta : ap;
        uint8_t old_protocol = iface == 0 ? g_wifi_nvs->sta_phym : g_wifi_nvs->ap_phym;
        int result = 0;

        if (old_protocol != protocol ||
            old_protocol != *ic_phymode || secondary_changed) {
            uint8_t value = (uint8_t)protocol;
            *nvs_phym = value;
            *ic_phymode = value;
            if (vif != 0)
                vif->phymode = value;
            if (band == current_band)
                ieee80211_protocol_attach(vif, band, protocol);

            uint8_t save = g_ic.storage == 0;
            result = wifi_nvs_set(key, *nvs_phym, save);
        } else if (wifi_nvs_compare_cfg_diff(key, &protocol) != 0) {
            uint32_t value = protocol;
            uint8_t save;
            if (iface == 0) {
                *nvs_phym = (uint8_t)value;
                save = g_ic.storage == 0;
            } else {
                save = g_ic.storage == 0;
                *nvs_phym = (uint8_t)value;
            }
            result = wifi_nvs_set(key, value, save);
        } else {
            uint32_t secondary_key = iface == 0 ? NVS_STA_LOWRATE : NVS_AP_LOWRATE;
            uint8_t *nvs_lowrate = iface == 0 ? &nvs->sta_lowrate : &nvs->ap_lowrate;
            if (wifi_nvs_compare_cfg_diff(secondary_key, &secondary) != 0) {
                uint8_t value = secondary;
                uint8_t save = g_ic.storage == 0;
                *nvs_lowrate = value;
                (void)wifi_nvs_set(secondary_key, value, save);
            }
        }

        if (result != 0)
            return result;
    }

    g_ic.beacon_update_pending = 1;
    return wifi_nvs_commit();
}
