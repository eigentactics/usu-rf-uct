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

extern int wifi_check_chan_param(uint8_t, uint8_t);
extern int ieee80211_regdomain_check_ap_channel(uint8_t);
extern void chm_set_home_channel(const uint8_t *);
extern void chm_set_current_channel(const uint8_t *);
extern int chm_get_current_band(void);
extern int chm_get_band_from_chan(uint8_t);
extern int cnx_softap_csa(const uint8_t *, int);
extern void wifi_log(int, int, int, const char *, ...);

/* Kept out of line: this function's fixture is partial, so its code stays identical. */
static uint32_t load_u32(const void *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

/* arg.bytes[0] is the primary channel, arg.bytes[1] the wifi_second_chan_t. */
int wifi_set_channel_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    const uint8_t secondary = req->arg.bytes[1];
    const uint8_t primary = req->arg.bytes[0];
    const uint8_t mode = g_wifi_nvs->opmode;
    const struct net80211_vap *sta;
    struct net80211_vap *ap;
    memcpy(&sta, &g_ic.sta_vif, sizeof sta);
    memcpy(&ap, &g_ic.ap_vif, sizeof ap);
    const uint8_t scan_flags = gScanStruct.ss_state;
    _Alignas(4) uint8_t channel[2];

    if (!wifi_check_chan_param(primary, secondary))
        return ESP_ERR_INVALID_ARG;

    if (mode == WIFI_MODE_AP || mode == WIFI_MODE_APSTA) {
        if (!ieee80211_regdomain_check_ap_channel(primary))
            return ESP_ERR_INVALID_ARG;
    }

    bool sta_ready = true;
    if ((mode == WIFI_MODE_STA || mode == WIFI_MODE_APSTA) && sta != NULL)
        sta_ready = load_u32(&sta->state) == NET80211_S_INIT &&
                    (scan_flags & NET80211_SCAN_SS_RUNNING) == 0;

    bool ap_has_clients = false;
    if (mode == WIFI_MODE_AP || mode == WIFI_MODE_APSTA) {
        /* Reload NVS after the channel validation calls. */
        const unsigned max_clients = g_wifi_nvs->ap_max_conn;
        if (ap != NULL) {
            for (unsigned i = 0; i < max_clients; ++i) {
                /* slot i + 1: nodes[1..10], then nodes_ext[] */
                const unsigned offset =
                    offsetof(struct net80211_vap, nodes) +
                    sizeof(struct net80211_node *) + 4u * i +
                    (i >= NET80211_AP_NODE_SLOTS - 1
                         ? offsetof(struct net80211_vap, nodes_ext) -
                               offsetof(struct net80211_vap, nodes) -
                               sizeof(((struct net80211_vap *)0)->nodes)
                         : 0u);
                if (load_u32((const uint8_t *)ap + offset) != 0) {
                    ap_has_clients = true;
                    break;
                }
            }
        }
    }

    if (mode == WIFI_MODE_AP && ap_has_clients) {
        const int current_band = chm_get_current_band();
        if (current_band == chm_get_band_from_chan(primary)) {
            channel[0] = primary;
            channel[1] = secondary;
            return cnx_softap_csa(channel, 0);
        }
    } else if (mode == WIFI_MODE_NULL || mode == WIFI_MODE_AP ||
               ((mode == WIFI_MODE_STA || mode == WIFI_MODE_APSTA) &&
                sta_ready && !ap_has_clients)) {
        channel[0] = primary;
        channel[1] = secondary;
        chm_set_home_channel(channel);

        channel[0] = primary;
        channel[1] = secondary;
        chm_set_current_channel(channel);

        if (ap != NULL) {
            ap->chan[0] = primary;
            ap->chan[1] = secondary;
        }
        return 0;
    }

    wifi_log(1, 2, 2, "STA is scanning or connecting, or AP has connected with external STAs, cannot set channel\n");
    return -1;
}
