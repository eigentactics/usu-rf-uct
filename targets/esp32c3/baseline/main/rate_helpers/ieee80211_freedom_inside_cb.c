/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"

extern void ieee80211_get_tx_info_from_eb(uint8_t *, uint8_t *);

/* Use an alias so the compiler does not replace the external memset call. */
extern void *external_memset(void *, int, size_t) __asm__("memset");

typedef void (*raw_80211_tx_cb_t)(uint8_t *tx_info);

void ieee80211_freedom_inside_cb(uint8_t *eb)
{
    _Alignas(4) uint8_t tx_info[28];
    external_memset(tx_info, 0, sizeof tx_info);

    raw_80211_tx_cb_t callback = (raw_80211_tx_cb_t)g_ic.raw_80211_tx_cb;
    if (callback != NULL) {
        ieee80211_get_tx_info_from_eb(eb, tx_info);
        callback(tx_info);
    }
}
