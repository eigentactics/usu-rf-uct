/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/node.h"
#include "net80211/nvs.h"

extern uint8_t *cnx_probe_rc_nvs __asm__("g_wifi_nvs");

extern uint8_t *chm_get_current_channel(void);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern void chm_start_op(const void *, uint32_t, uint32_t, void *,
                         uint32_t, void *);
extern int ieee80211_send_probereq(void *, const uint8_t *, const uint8_t *,
                                  const uint8_t *, const uint8_t *, uint8_t,
                                  uint32_t, uint32_t);

void cnx_probe_rc(uint8_t *rc)
{
    uint8_t mac[6];
    uint8_t *nvs = cnx_probe_rc_nvs;
    uint8_t *current_channel = chm_get_current_channel();

    wifi_get_macaddr(0, mac);

    if (rc[offsetof(struct net80211_node, chan)] != current_channel[0]) {
        chm_start_op(rc + offsetof(struct net80211_node, chan),
                     0, 0, (void *)cnx_probe_rc, 0, rc);
        return;
    }

    (void)ieee80211_send_probereq(
        rc, mac, rc + offsetof(struct net80211_node, macaddr),
        rc + offsetof(struct net80211_node, macaddr),
        nvs + offsetof(struct wifi_nvs, sta_ssid) + sizeof(uint32_t),
        nvs[offsetof(struct wifi_nvs, sta_ssid)], 0, 0);
}
