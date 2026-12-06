/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern int chm_get_current_band(void);
extern int ieee80211_phy_init(struct net80211_vap *, uint32_t, uint32_t);
extern void ieee80211_ht_attach(struct net80211_vap *);
extern void sta_rx_cb(void);
extern void sta_michael_mic_failure(void);
extern void ic_register_rx_cb(void *, int);
extern void ic_register_michael_mic_failure_cb(void *);
extern void ieee80211_setup_pmf(void);
extern void ic_set_interface(int, void *);

/* Keep the external memcpy call even when the copy size is constant. */
extern void *sta_memcpy(void *, const void *, size_t) __asm__("memcpy");

int wifi_create_sta(void)
{
    static const uint8_t broadcast_mac[6] = {
        0xff, 0xff, 0xff, 0xff, 0xff, 0xff
    };

    if (g_ic.sta_vif == NULL) {
        struct net80211_vap *sta = g_osi_funcs_p->_wifi_zalloc(sizeof *sta);
        if (sta == NULL)
            return ESP_ERR_NO_MEM;

        const struct wifi_nvs *nvs = g_wifi_nvs;
        sta->iface = 0;
        sta->state = NET80211_S_INIT;

        uint8_t mode = nvs->sta_phym;
        g_ic.sta_vif = (uint8_t *)sta;
        g_ic.sta_phymode[0] = mode;
        sta->phymode = mode;
        sta->inactive_time = nvs->sta_ina_time;

        sta->bcast_node = g_osi_funcs_p->_wifi_zalloc(sizeof(struct net80211_node));

        int band = chm_get_current_band();
        g_ic.sta_phybw[0] = g_wifi_nvs->sta_phybw;
        uint8_t phy_mode = g_ic.sta_phymode[band == 1 ? 0 : 1];

        struct net80211_node *node = sta->bcast_node;
        if (node == NULL) {
            g_osi_funcs_p->_free(sta);
            g_ic.sta_vif = NULL;
            return ESP_ERR_NO_MEM;
        }

        sta_memcpy(node->macaddr, broadcast_mac, sizeof broadcast_mac);
        (void)ieee80211_phy_init(sta, (uint8_t)band, phy_mode);
        sta->bcast_node->vap = sta;

        if (phy_mode == 3)
            ieee80211_ht_attach(sta);

        ic_register_rx_cb((void *)sta_rx_cb, 0);
        ic_register_michael_mic_failure_cb((void *)sta_michael_mic_failure);
        ieee80211_setup_pmf();
    }

    ic_set_interface(0, g_ic.sta_vif);
    return ESP_OK;
}
