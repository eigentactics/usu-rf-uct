/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern uint8_t wifi_sta_get_aid_ic[] __asm__("g_ic");

int esp_wifi_sta_get_aid_local(uint16_t *aid)
{
    const uint8_t *sta;
    const uint8_t *node;
    uint16_t raw_aid;

    memcpy(&sta,
           wifi_sta_get_aid_ic + offsetof(struct ieee80211com, sta_vif),
           sizeof sta);
    if (sta == NULL) {
        *aid = 0;
    } else {
        memcpy(&node, sta + offsetof(struct net80211_vap, bss), sizeof node);
        if (node != NULL) {
            memcpy(&raw_aid, node + offsetof(struct net80211_node, associd),
                   sizeof raw_aid);
            *aid = (uint16_t)(raw_aid & 0x3fffu);
        }
    }

    return 0;
}
