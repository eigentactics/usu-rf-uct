/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"

extern int esp_wifi_get_config(int, void *);
extern void ieee80211_send_mgmt(void *, uint32_t, uint32_t);

typedef uint8_t *wifi_ptr_word __attribute__((__may_alias__));

int wifi_mesh_sta_disassoc(void *arg)
{
    (void)arg;
    uint8_t *sta = g_ic.sta_vif;
    if (sta == NULL)
        return -1;
    uint8_t *node = *(wifi_ptr_word *)(sta + 228);
    if (node == NULL)
        node = *(wifi_ptr_word *)(sta + 232);
    _Alignas(8) uint8_t config[184]; /* wifi_config_t */
    memset(config, 0, sizeof config);
    (void)esp_wifi_get_config(0, config); /* WIFI_IF_STA */
    memcpy(node + 4, config + 101, 6); /* wifi_sta_config_t.bssid */
    ieee80211_send_mgmt(node, 160u, 8u); /* IEEE80211_FC0_SUBTYPE_DISASSOC, reason 8 */
    return 0;
}
