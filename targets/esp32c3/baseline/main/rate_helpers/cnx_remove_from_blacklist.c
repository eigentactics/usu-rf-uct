/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(int, int, int, const char *, ...);

void cnx_remove_from_blacklist(const uint8_t *bssid)
{
    struct net80211_blacklist_entry **link = &g_cnxMgr.blacklist;
    uint8_t *count = &g_cnxMgr.blacklist_count;

    wifi_log(1, 4, 4,
             "remove bssid %02x:%02x:%02x:%02x:%02x:%02x from blacklist, cnt=%d",
             (unsigned)bssid[0], (unsigned)bssid[1], (unsigned)bssid[2],
             (unsigned)bssid[3], (unsigned)bssid[4], (unsigned)bssid[5],
             (unsigned)*count);

    struct net80211_blacklist_entry *node = *link;
    while (node != NULL) {
        int match = memcmp(bssid, node->bssid, sizeof node->bssid) == 0;
        struct net80211_blacklist_entry **next_link = &node->next;
        struct net80211_blacklist_entry *next = *next_link;

        if (match) {
            *link = next;
            g_osi_funcs_p->_free(node);
            *count = (uint8_t)(*count - 1);
            return;
        }

        link = next_link;
        node = next;
    }
}
