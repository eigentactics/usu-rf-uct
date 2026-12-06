/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"

extern uint8_t *cnx_rc_search(uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint8_t *esp_wifi_sta_get_ie(uint8_t *bssid, uint8_t element_id)
{
    if (g_ic.sta_vif == NULL)
        return NULL;
    uint8_t *bss = cnx_rc_search(bssid);
    if (bss == NULL) {
        wifi_log(1, 64, 4, "AP bss not found in rc list");
        return NULL;
    }
    switch (element_id) {
    case 41:
        return (uint8_t *)(uintptr_t)load_le32(
            bss + offsetof(struct net80211_node, rsn_override_ie));
    case 43:
        return (uint8_t *)(uintptr_t)load_le32(
            bss + offsetof(struct net80211_node, rsn_override_2_ie));
    case IEEE80211_ELEMID_RSN:
        return bss + offsetof(struct net80211_node, rsn_ie);
    case IEEE80211_ELEMID_RSNXE:
        return (uint8_t *)(uintptr_t)load_le32(
            bss + offsetof(struct net80211_node, rsnxe_ie));
    default:
        wifi_log(1, 64, 4, "Invalid element Id for get ie");
        return NULL;
    }
}
