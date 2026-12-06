/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern uint8_t ieee80211_ethbroadcast[6];

extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern void pm_send_probe_start(void);
extern void pm_send_probe_stop(void);
extern int ieee80211_send_probereq(void *, const uint8_t *,
                                  const uint8_t *, const uint8_t *,
                                  const uint8_t *, uint8_t,
                                  uint32_t, uint32_t);

/* Beacon-timeout recovery: probe the AP directly twice, then by broadcast. */
void send_ap_probe(void)
{
    struct net80211_node *bss = net80211_sta_vap()->bss;
    struct wifi_nvs *nvs = g_wifi_nvs;
    _Alignas(8) uint8_t mac[8];

    wifi_get_macaddr(0, mac);

    if (bss == 0) {
        net80211_sta_vap()->probe_recovery = 5;
    } else {
        pm_send_probe_start();

        uint8_t count = net80211_sta_vap()->probe_recovery;
        uint32_t ssid_len_word;
        memcpy(&ssid_len_word, nvs->sta_ssid, sizeof ssid_len_word); /* sta.ssid starts with its length word */
        const uint8_t *target = count <= 2 ? bss->macaddr : ieee80211_ethbroadcast;

        if (ieee80211_send_probereq(bss, mac, target, target,
                                    nvs->sta_ssid + 4, (uint8_t)ssid_len_word, 0, 0) != 0) {
            pm_send_probe_stop();
        }
    }

    struct net80211_vap *sta = net80211_sta_vap();
    sta->probe_recovery = (uint8_t)(sta->probe_recovery + 1u);

    g_osi_funcs_p->_timer_disarm(sta->beacon_timer);
    g_osi_funcs_p->_timer_arm(net80211_sta_vap()->beacon_timer, 500, 0);
}
