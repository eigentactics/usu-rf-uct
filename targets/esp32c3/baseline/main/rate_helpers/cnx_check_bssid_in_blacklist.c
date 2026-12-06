/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/cnx.h"

/* Use an alias so the compiler retains the external memcmp call. */
extern int blacklist_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

int cnx_check_bssid_in_blacklist(const uint8_t *bssid)
{
    const struct net80211_blacklist_entry *entry = g_cnxMgr.blacklist;

    while (entry != NULL) {
        if (blacklist_memcmp(bssid, entry->bssid, sizeof entry->bssid) == 0)
            return 1;

        entry = entry->next;
    }

    return 0;
}
