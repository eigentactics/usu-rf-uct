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
extern void ap_rx_cb(void);
extern void ic_register_rx_cb(void *, int);
extern void ieee80211_setup_pmf(void);
extern void ic_set_interface(int, void *);

/* Keep the six-byte copy as a call to the external memcpy symbol. */
extern void *softap_memcpy(void *, const void *, size_t) __asm__("memcpy");

int wifi_create_softap(void)
{
    static const uint8_t broadcast[6] = {
        0xff, 0xff, 0xff, 0xff, 0xff, 0xff
    };

    if (g_ic.ap_vif == NULL) {
        struct net80211_vap *ap = g_osi_funcs_p->_wifi_zalloc(sizeof *ap);
        if (ap == NULL)
            return ESP_ERR_NO_MEM;

        const struct wifi_nvs *nvs = g_wifi_nvs;
        ap->iface = 1;
        uint8_t setting = nvs->ap_phym;
        g_ic.ap_vif = (uint8_t *)ap;
        g_ic.ap_phymode[0] = setting;
        ap->phymode = setting;
        ap->inactive_time = nvs->ap_ina_time;

        ap->nodes[0] = g_osi_funcs_p->_wifi_zalloc(sizeof(struct net80211_node));

        int band = chm_get_current_band();
        g_ic.ap_phybw[0] = g_wifi_nvs->ap_phybw;
        uint8_t phy_mode = g_ic.ap_phymode[band == 1 ? 0 : 1];

        struct net80211_node *node = ap->nodes[0];
        if (node == NULL) {
            g_osi_funcs_p->_free(ap);
            g_ic.ap_vif = NULL;
            return ESP_ERR_NO_MEM;
        }

        softap_memcpy(node->macaddr, broadcast, sizeof broadcast);
        node = ap->nodes[0];
        node->vap = ap;

        (void)ieee80211_phy_init(ap, (uint8_t)band, phy_mode);
        if (phy_mode == 3)
            ieee80211_ht_attach(ap);

        ic_register_rx_cb((void *)ap_rx_cb, 1);
        ieee80211_setup_pmf();
    }

    ic_set_interface(1, g_ic.ap_vif);
    return ESP_OK;
}
