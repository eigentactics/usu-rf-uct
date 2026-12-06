/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/vap.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* HT Protection field: non-HT mixed mode. */
#define IEEE80211_HTINFO_OPMODE_MIXED 3u

/*
 * Recompute the SoftAP's HT protection mode: mixed while any non-HT station
 * is associated or an overlapping BSS was reported. Returns 1 when it
 * changed (the caller then rebuilds the beacon).
 */
int hostap_ht_operation_update(struct net80211_vap *ap)
{
    const unsigned previous = ap->ht_opmode;

    wifi_log(1u, 0x40000u, 4u, "%s current operation mode=0x%X",
             "hostap_ht_operation_update", previous);

    const unsigned count = (unsigned)ap->nonht_sta_count |
                           ((unsigned)ap->obss_overlap << 8);
    const uint8_t operation = count != 0u ? IEEE80211_HTINFO_OPMODE_MIXED : 0u;

    if (operation == previous)
        return 0;

    ap->ht_opmode = operation;
    return 1;
}
