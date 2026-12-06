/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/node.h"
#include "net80211/nvs.h"

extern uint8_t *cnx_validate_owe_nvs_bytes __asm__("g_wifi_nvs");
extern int check_bss_queue(const void *);
extern void wifi_log(int, int, int, const char *, ...);

int cnx_validate_owe_bss(uint8_t *bss)
{
    uint32_t addr_first;
    uint16_t addr_last;

    if (cnx_validate_owe_nvs_bytes[offsetof(struct wifi_nvs, sta_owe)] == 0)
        return 1;

    memcpy(&addr_first,
           bss + offsetof(struct net80211_node, owe_transition_bssid),
           sizeof addr_first);
    if (addr_first == 0) {
        memcpy(&addr_last,
               bss + offsetof(struct net80211_node, owe_transition_bssid) + 4,
               sizeof addr_last);
        if (addr_last == 0)
            return 1;
    }

    if (bss[offsetof(struct net80211_node, owe_transition_ssid_len)] != 0 &&
        check_bss_queue(
            bss + offsetof(struct net80211_node, owe_transition_bssid)) != 0)
        return 1;

    wifi_log(1, 4, 4,
             "owe half %02x:%02x:%02x:%02x:%02x:%02x pair incomplete (ssid_len=%d, open half %02x:%02x:%02x:%02x:%02x:%02x), skip",
             (unsigned)bss[offsetof(struct net80211_node, macaddr) + 0],
             (unsigned)bss[offsetof(struct net80211_node, macaddr) + 1],
             (unsigned)bss[offsetof(struct net80211_node, macaddr) + 2],
             (unsigned)bss[offsetof(struct net80211_node, macaddr) + 3],
             (unsigned)bss[offsetof(struct net80211_node, macaddr) + 4],
             (unsigned)bss[offsetof(struct net80211_node, macaddr) + 5],
             (unsigned)bss[offsetof(struct net80211_node,
                                    owe_transition_ssid_len)],
             (unsigned)bss[offsetof(struct net80211_node,
                                    owe_transition_bssid) + 0],
             (unsigned)bss[offsetof(struct net80211_node,
                                    owe_transition_bssid) + 1],
             (unsigned)bss[offsetof(struct net80211_node,
                                    owe_transition_bssid) + 2],
             (unsigned)bss[offsetof(struct net80211_node,
                                    owe_transition_bssid) + 3],
             (unsigned)bss[offsetof(struct net80211_node,
                                    owe_transition_bssid) + 4],
             (unsigned)bss[offsetof(struct net80211_node,
                                    owe_transition_bssid) + 5]);
    return 0;
}
