/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/cnx.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int cnx_check_bssid_in_blacklist(const uint8_t *);

/* Use a distinct C name so the six-byte copy remains an external call. */
extern void *blacklist_copy(void *, const void *, size_t) __asm__("memcpy");

void cnx_add_to_blacklist(const uint8_t *bssid)
{
    struct net80211_blacklist_entry *volatile *const head =
        &g_cnxMgr.blacklist;
    volatile uint8_t *const count = &g_cnxMgr.blacklist_count;
    unsigned int initial_count = *count;

    wifi_log(1, 4, 4, "add bssid %02x:%02x:%02x:%02x:%02x:%02x to blacklist, cnt=%d",
             (unsigned int)bssid[0], (unsigned int)bssid[1],
             (unsigned int)bssid[2], (unsigned int)bssid[3],
             (unsigned int)bssid[4], (unsigned int)bssid[5], initial_count);

    struct net80211_blacklist_entry *entry =
        g_osi_funcs_p->_wifi_malloc(sizeof *entry);
    if (entry == NULL) {
        wifi_log(1, 4, 2, "add to blacklist: out of memory!");
        return;
    }

    blacklist_copy(entry->bssid, bssid, sizeof entry->bssid);

    struct net80211_blacklist_entry *old_head = *head;
    entry->next = NULL;

    if (old_head != NULL) {
        if (cnx_check_bssid_in_blacklist(bssid) != 0) {
            wifi_log(1, 4, 4, "already in blacklist");
            g_osi_funcs_p->_free(entry);
            return;
        }
        entry->next = old_head;
    }

    uint8_t current_count = *count;
    *head = entry;
    *count = (uint8_t)(current_count + 1);
}
